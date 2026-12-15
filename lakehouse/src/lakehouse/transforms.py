"""Pure PySpark transformations for the PH food price lakehouse.

No Delta/Databricks-specific code lives here, so everything is unit-testable
with a plain local SparkSession. The notebooks handle Delta I/O.
"""
from pyspark.sql import DataFrame, Window
from pyspark.sql import functions as F

# Natural key that identifies one price observation
NATURAL_KEY = ["price_date", "market", "commodity", "unit", "price_type"]


def clean_food_prices(bronze: DataFrame):
    """Bronze (all strings) -> (valid_typed_rows, rejected_rows_with_reason).

    - drops the HXL tag row (first data row starts with '#')
    - trims text, casts types
    - rows failing a rule go to the rejected DataFrame instead of being lost
    """
    typed = (
        bronze.filter(~F.col("date").startswith("#"))
        .select(
            F.to_date("date", "yyyy-MM-dd").alias("price_date"),
            F.trim("admin1").alias("region"),
            F.trim("admin2").alias("province"),
            F.trim("market").alias("market"),
            F.trim("category").alias("category"),
            F.trim("commodity").alias("commodity"),
            F.trim("unit").alias("unit"),
            F.lower(F.trim("pricetype")).alias("price_type"),
            F.col("price").cast("double").alias("price_php"),
            F.col("usdprice").cast("double").alias("price_usd"),
            "_ingested_at",
            "_source_file",
        )
    )
    reason = (
        F.when(F.col("price_date").isNull(), "invalid_date")
        .when(F.col("price_php").isNull(), "missing_price")
        .when(F.col("price_php") <= 0, "non_positive_price")
        .when(F.col("market").isNull() | (F.col("market") == ""), "missing_market")
    )
    flagged = typed.withColumn("reject_reason", reason)
    valid = flagged.filter(F.col("reject_reason").isNull()).drop("reject_reason")
    rejected = flagged.filter(F.col("reject_reason").isNotNull())
    return valid, rejected


def dedupe_latest(df: DataFrame, keys=NATURAL_KEY) -> DataFrame:
    """Keep the most recently ingested row per natural key."""
    w = Window.partitionBy(*keys).orderBy(F.col("_ingested_at").desc())
    return df.withColumn("_rn", F.row_number().over(w)).filter("_rn = 1").drop("_rn")


def monthly_prices(silver: DataFrame) -> DataFrame:
    """Gold: average retail price per region / category / commodity / unit / month."""
    return (
        silver.filter(F.col("price_type") == "retail")
        .withColumn("month", F.trunc("price_date", "month"))
        .groupBy("month", "region", "category", "commodity", "unit")
        .agg(
            F.round(F.avg("price_php"), 2).alias("avg_price_php"),
            F.count("*").alias("n_obs"),
        )
    )


def add_mom_change(monthly: DataFrame) -> DataFrame:
    """Add month-over-month % change. Only computed when the previous row is
    exactly the previous calendar month (gaps give NULL, not a wrong number)."""
    w = Window.partitionBy("region", "commodity", "unit").orderBy("month")
    prev_month = F.lag("month").over(w)
    prev_price = F.lag("avg_price_php").over(w)
    is_consecutive = prev_month == F.add_months(F.col("month"), -1)
    return monthly.withColumn(
        "mom_pct_change",
        F.when(
            is_consecutive,
            F.round((F.col("avg_price_php") - prev_price) / prev_price * 100, 2),
        ),
    )


def regional_price_gap(monthly: DataFrame) -> DataFrame:
    """Gold: for each commodity/unit/month, the cheapest vs most expensive
    region and the % gap between them (needs at least 2 regions)."""
    return (
        monthly.groupBy("month", "commodity", "unit")
        .agg(
            F.countDistinct("region").alias("n_regions"),
            F.max("avg_price_php").alias("max_price_php"),
            F.min("avg_price_php").alias("min_price_php"),
            F.max_by("region", "avg_price_php").alias("priciest_region"),
            F.min_by("region", "avg_price_php").alias("cheapest_region"),
        )
        .filter(F.col("n_regions") >= 2)
        .withColumn(
            "gap_pct",
            F.round((F.col("max_price_php") - F.col("min_price_php"))
                    / F.col("min_price_php") * 100, 2),
        )
    )
