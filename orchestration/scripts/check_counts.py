"""Reconciliation gate: every RAW monthly row must be in the fact table."""
from snow import connect

conn = connect("TRANSFORMER")
cur = conn.cursor()
raw = cur.execute("SELECT COUNT(*) FROM PH_WAREHOUSE.RAW.monthly_prices").fetchone()[0]
fact = cur.execute("SELECT COUNT(*) FROM PH_WAREHOUSE.MARTS.FACT_MONTHLY_PRICE").fetchone()[0]
print(f"raw={raw} fact={fact}")
assert raw == fact, f"Row count mismatch: raw={raw}, fact={fact}. If old months changed, run dbt with --full-refresh."
conn.close()
