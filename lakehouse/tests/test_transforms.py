import datetime as dt
import pytest
from pyspark.sql import SparkSession, functions as F
from lakehouse import transforms as T

@pytest.fixture(scope="session")
def spark():
    s = (SparkSession.builder.master("local[1]").appName("tests")
         .config("spark.ui.enabled", "false")
         .config("spark.sql.shuffle.partitions", "1").getOrCreate())
    yield s
    s.stop()

BRONZE_COLS = ["date", "admin1", "admin2", "market", "category", "commodity",
               "unit", "pricetype", "price", "usdprice", "_ingested_at", "_source_file"]

def bronze(spark, rows):
    return spark.createDataFrame(rows, BRONZE_COLS)

def row(date, region="NCR", market="Manila", commodity="Rice (regular, milled)",
        unit="KG", ptype="Retail", price="50", ts="2026-01-01 00:00:00"):
    return (date, region, "Metro Manila", market, "cereals and tubers", commodity,
            unit, ptype, price, "0.9", ts, "f.csv")

def test_hxl_row_is_dropped(spark):
    df = bronze(spark, [row("#date", price="#value"), row("2026-01-15")])
    valid, rejected = T.clean_food_prices(df)
    assert valid.count() == 1 and rejected.count() == 0

def test_bad_rows_are_quarantined_with_reason(spark):
    df = bronze(spark, [
        row("2026-01-15"),
        row("not-a-date"),
        row("2026-01-15", price="abc"),
        row("2026-01-15", price="-5"),
        row("2026-01-15", market=""),
    ])
    valid, rejected = T.clean_food_prices(df)
    reasons = {r["reject_reason"] for r in rejected.collect()}
    assert valid.count() == 1
    assert reasons == {"invalid_date", "missing_price", "non_positive_price", "missing_market"}

def test_types_and_normalisation(spark):
    df = bronze(spark, [row("2026-01-15", ptype=" Retail ", market="  Manila ")])
    valid, _ = T.clean_food_prices(df)
    r = valid.collect()[0]
    assert r["price_date"] == dt.date(2026, 1, 15)
    assert r["price_type"] == "retail" and r["market"] == "Manila"
    assert isinstance(r["price_php"], float)

def test_dedupe_keeps_latest_ingested(spark):
    df = bronze(spark, [
        row("2026-01-15", price="50", ts="2026-01-01 00:00:00"),
        row("2026-01-15", price="55", ts="2026-02-01 00:00:00"),
    ])
    valid, _ = T.clean_food_prices(df)
    out = T.dedupe_latest(valid).collect()
    assert len(out) == 1 and out[0]["price_php"] == 55.0

def silver_df(spark, rows):
    # (price_date, region, commodity, unit, price_type, price_php)
    return spark.createDataFrame(
        [(dt.date.fromisoformat(d), r, c, u, p, v) for d, r, c, u, p, v in rows],
        ["price_date", "region", "commodity", "unit", "price_type", "price_php"]).withColumn("category", F.lit("cereals and tubers"))

def test_monthly_prices_only_retail_and_averaged(spark):
    s = silver_df(spark, [
        ("2026-01-05", "NCR", "Rice", "KG", "retail", 50.0),
        ("2026-01-20", "NCR", "Rice", "KG", "retail", 60.0),
        ("2026-01-10", "NCR", "Rice", "KG", "wholesale", 10.0),
    ])
    out = T.monthly_prices(s).collect()
    assert len(out) == 1
    assert out[0]["avg_price_php"] == 55.0 and out[0]["n_obs"] == 2

def test_mom_change_and_gap_handling(spark):
    s = silver_df(spark, [
        ("2026-01-10", "NCR", "Rice", "KG", "retail", 50.0),
        ("2026-02-10", "NCR", "Rice", "KG", "retail", 55.0),   # +10% vs Jan
        ("2026-04-10", "NCR", "Rice", "KG", "retail", 60.0),   # Mar missing -> NULL
    ])
    out = {r["month"]: r["mom_pct_change"]
           for r in T.add_mom_change(T.monthly_prices(s)).collect()}
    assert out[dt.date(2026, 1, 1)] is None
    assert out[dt.date(2026, 2, 1)] == 10.0
    assert out[dt.date(2026, 4, 1)] is None

def test_regional_price_gap(spark):
    s = silver_df(spark, [
        ("2026-01-10", "NCR", "Rice", "KG", "retail", 60.0),
        ("2026-01-10", "Region VI", "Rice", "KG", "retail", 48.0),
        ("2026-01-10", "NCR", "Onion", "KG", "retail", 100.0),  # one region only
    ])
    out = T.regional_price_gap(T.monthly_prices(s)).collect()
    assert len(out) == 1
    r = out[0]
    assert r["priciest_region"] == "NCR" and r["cheapest_region"] == "Region VI"
    assert r["gap_pct"] == 25.0
