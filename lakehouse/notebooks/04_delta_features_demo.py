# Databricks notebook source
# MAGIC %md
# MAGIC # 04 · Delta Lake features (screenshots for your case study)

# COMMAND ----------
import sys; sys.path.append("../src")
from lakehouse import config as C

# 1) Transaction log / audit trail
display(spark.sql(f"DESCRIBE HISTORY {C.SILVER}"))

# COMMAND ----------
# 2) Time travel: query an earlier version, or restore it
display(spark.sql(f"SELECT count(*) AS rows_v0 FROM {C.SILVER} VERSION AS OF 0"))
# spark.sql(f"RESTORE TABLE {C.SILVER} TO VERSION AS OF 0")   # undo a bad load

# COMMAND ----------
# 3) Schema enforcement: writing a mismatched schema is rejected
from pyspark.sql import Row
try:
    spark.createDataFrame([Row(wrong_column="x")]).write.format("delta").mode("append").saveAsTable(C.SILVER)
except Exception as e:
    print("Rejected as expected:", type(e).__name__)
