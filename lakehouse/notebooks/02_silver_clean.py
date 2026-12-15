# Databricks notebook source
# MAGIC %md
# MAGIC # 02 · Silver: typed, validated, de-duplicated (idempotent MERGE)
# MAGIC Only bronze rows ingested since the last silver run are processed. Bad rows go to a
# MAGIC quarantine table with a reason instead of being silently dropped.

# COMMAND ----------
import sys; sys.path.append("../src")
from pyspark.sql import functions as F
from delta.tables import DeltaTable
from lakehouse import config as C, transforms as T
spark.conf.set("spark.sql.ansi.enabled", "false")

# COMMAND ----------
# Incremental window: only new bronze rows
if spark.catalog.tableExists(C.SILVER):
    last = spark.table(C.SILVER).agg(F.max("_ingested_at")).first()[0]
else:
    last = None
bronze = spark.table(C.BRONZE)
if last:
    bronze = bronze.filter(F.col("_ingested_at") > F.lit(last))

valid, rejected = T.clean_food_prices(bronze)
valid = T.dedupe_latest(valid)

# COMMAND ----------
# Quarantine rejected rows
rejected.write.format("delta").mode("append").saveAsTable(C.QUARANTINE)

# Upsert valid rows (null-safe equality on the natural key)
if not spark.catalog.tableExists(C.SILVER):
    valid.write.format("delta").saveAsTable(C.SILVER)
else:
    cond = " AND ".join(f"t.{k} <=> s.{k}" for k in T.NATURAL_KEY)
    (DeltaTable.forName(spark, C.SILVER).alias("t")
        .merge(valid.alias("s"), cond)
        .whenMatchedUpdateAll()
        .whenNotMatchedInsertAll()
        .execute())

# COMMAND ----------
print("silver rows:", spark.table(C.SILVER).count())
print("rejected rows (all runs):", spark.table(C.QUARANTINE).count())
display(spark.table(C.QUARANTINE).groupBy("reject_reason").count())
