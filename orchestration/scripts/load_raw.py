"""Upload the exported gold CSVs to the stage and reload the RAW tables."""
from snow import connect

DATA = "/opt/airflow/data"
FILES = [("gold_monthly_prices.csv", "monthly_prices"),
         ("gold_regional_price_gap.csv", "regional_price_gap")]
FMT = "(TYPE=CSV SKIP_HEADER=1 FIELD_OPTIONALLY_ENCLOSED_BY='\"' NULL_IF=('', 'NULL'))"

conn = connect("LOADER")
cur = conn.cursor()
for fname, table in FILES:
    path = f"{DATA}/{fname}"
    expected = sum(1 for _ in open(path)) - 1          # data rows in the file
    cur.execute(f"PUT file://{path} @gold_stage AUTO_COMPRESS=FALSE OVERWRITE=TRUE")
    cur.execute(f"TRUNCATE TABLE {table}")
    cur.execute(f"COPY INTO {table} FROM @gold_stage PATTERN='.*{fname}' "
                f"FILE_FORMAT={FMT} ON_ERROR=ABORT_STATEMENT FORCE=TRUE")
    loaded = cur.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
    print(f"{table}: file rows={expected}, loaded={loaded}")
    assert loaded == expected, f"{table}: loaded {loaded} but file has {expected}"
conn.close()
