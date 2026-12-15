# Databricks notebook source
# MAGIC %md
# MAGIC # 03 · Gold: analytics-ready tables
# MAGIC `gold_monthly_prices` (with MoM % change) and `gold_regional_price_gap`.
# MAGIC These are what the Snowflake warehouse (project 2) and BI tools consume.

# COMMAND ----------
import sys; sys.path.append("../src")
from lakehouse import config as C, transforms as T

silver = spark.table(C.SILVER)
monthly = T.add_mom_change(T.monthly_prices(silver))
gap = T.regional_price_gap(monthly)

monthly.write.format("delta").mode("overwrite").option("overwriteSchema", "true").saveAsTable(C.GOLD_MONTHLY)
gap.write.format("delta").mode("overwrite").option("overwriteSchema", "true").saveAsTable(C.GOLD_GAP)

# COMMAND ----------
# File compaction + data skipping for common filter columns
spark.sql(f"OPTIMIZE {C.GOLD_MONTHLY} ZORDER BY (commodity, region)")

# COMMAND ----------
display(spark.table(C.GOLD_GAP).orderBy("gap_pct", ascending=False).limit(10))
