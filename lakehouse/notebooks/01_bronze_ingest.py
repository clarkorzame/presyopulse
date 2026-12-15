# Databricks notebook source
# MAGIC %md
# MAGIC # 01 · Bronze: incremental raw ingestion (Auto Loader)
# MAGIC Raw CSVs land in S3 (or a UC Volume). Auto Loader picks up only **new files** each run.
# MAGIC Everything is stored as strings in bronze, so a bad value can never break ingestion.

# COMMAND ----------
import sys; sys.path.append("../src")
from pyspark.sql import functions as F
from lakehouse import config as C

# Free Edition: use a Unity Catalog Volume (create it once, see README). S3 paths also work on paid workspaces.
dbutils.widgets.text("raw_path", "/Volumes/workspace/ph_economic/raw/wfp_food_prices/")
dbutils.widgets.text("meta_path", "/Volumes/workspace/ph_economic/raw/_meta/bronze_food_prices")
raw_path, meta_path = dbutils.widgets.get("raw_path"), dbutils.widgets.get("meta_path")

spark.sql(f"CREATE SCHEMA IF NOT EXISTS {C.CATALOG}.{C.SCHEMA}")
spark.sql(f"CREATE VOLUME IF NOT EXISTS {C.CATALOG}.{C.SCHEMA}.raw")

# COMMAND ----------
stream = (
    spark.readStream.format("cloudFiles")
    .option("cloudFiles.format", "csv")
    .option("header", "true")
    .option("cloudFiles.inferColumnTypes", "false")      # keep everything as string
    .option("cloudFiles.schemaLocation", f"{meta_path}/schema")
    .load(raw_path)
    .withColumn("_ingested_at", F.current_timestamp())
    .withColumn("_source_file", F.col("_metadata.file_path"))
)

(stream.writeStream
    .option("checkpointLocation", f"{meta_path}/checkpoint")
    .option("mergeSchema", "true")
    .trigger(availableNow=True)          # process what's new, then stop (batch-style, cheap)
    .toTable(C.BRONZE)
    .awaitTermination())

# COMMAND ----------
print("bronze rows:", spark.table(C.BRONZE).count())
