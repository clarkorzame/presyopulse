# Databricks notebook source
# MAGIC %md
# MAGIC # 05 · Export gold tables as CSV (handoff to Snowflake, Part 2)
# MAGIC Writes one CSV per gold table into the Volume. Download them from Catalog Explorer
# MAGIC (Volumes > raw > export) and upload to the Snowflake internal stage.

# COMMAND ----------
import sys; sys.path.append("../src")
from lakehouse import config as C

out = f"/Volumes/{C.CATALOG}/{C.SCHEMA}/raw/export"
for name, table in [("gold_monthly_prices", C.GOLD_MONTHLY), ("gold_regional_price_gap", C.GOLD_GAP)]:
    (spark.table(table).coalesce(1).write.mode("overwrite")
        .option("header", "true").option("dateFormat", "yyyy-MM-dd").csv(f"{out}/{name}"))
    print("wrote", f"{out}/{name}", spark.table(table).count(), "rows")
