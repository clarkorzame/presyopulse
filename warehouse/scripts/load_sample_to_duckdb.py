"""Load a sample folder into the local DuckDB 'raw' schema (stands in for Snowflake COPY INTO)."""
import sys, duckdb

folder = sys.argv[1]
con = duckdb.connect("dbt/dev.duckdb")
con.execute("create schema if not exists raw")
for src, tbl in [("gold_monthly_prices", "monthly_prices"), ("gold_regional_price_gap", "regional_price_gap")]:
    con.execute(f"create or replace table raw.{tbl} as select * from read_csv_auto('{folder}/{src}.csv', header=true)")
    print(tbl, con.execute(f"select count(*) from raw.{tbl}").fetchone()[0], "rows")
