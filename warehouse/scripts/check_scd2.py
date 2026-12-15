"""Verify SCD Type 2 behaviour after the second load. Exits non-zero on failure."""
import duckdb, sys

con = duckdb.connect("dbt/dev.duckdb", read_only=True)
q = lambda s: con.execute(s).fetchall()

versions = q("select commodity_name, count(*) from marts.dim_commodity group by 1 order by 1")
print("versions per commodity:", versions)
v = dict(versions)
assert v["Onions (red)"] == 2, "onions should have 2 versions"
assert all(n == 1 for k, n in v.items() if k != "Onions (red)"), "others should have 1 version"

# Old facts keep the OLD version; new months use the CURRENT version
rows = q("""
select f.date_key, c.category, c.is_current, count(*)
from marts.fact_monthly_price f join marts.dim_commodity c using (commodity_key)
where c.commodity_name = 'Onions (red)'
group by 1, 2, 3 order by 1""")
for r in rows: print(r)
old = {r[0] for r in rows if not r[2]}
new = {r[0] for r in rows if r[2]}
assert old == {202601, 202602, 202603, 202604}, old
assert new == {202605, 202606}, new
print("SCD2 check passed")
