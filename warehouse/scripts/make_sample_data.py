"""Generate SYNTHETIC sample data shaped like the Databricks gold tables.
For local testing only. These are NOT real prices.

load1: Jan-Apr 2026.  load2: Jan-Jun 2026, with 'Onions (red)' reclassified to a new
category, to demonstrate an SCD Type 2 change.
"""
import csv, os
from datetime import date

REGIONS = {"NCR": 1.10, "Region IV-A": 1.00, "Region VII": 0.92}
COMMODITIES = [  # name, category, unit, base price
    ("Rice (regular, milled)", "cereals and tubers", "KG", 50.0),
    ("Onions (red)", "vegetables and fruits", "KG", 120.0),
    ("Pork (with bones)", "meat, fish and eggs", "KG", 330.0),
    ("Eggs", "meat, fish and eggs", "30 pcs", 255.0),
]
HERE = os.path.dirname(__file__)
OUT = os.path.join(HERE, "..", "sample_data")


def build(months, onion_category):
    monthly = []
    prev = {}
    for mi, m in enumerate(months):
        for region, rf in REGIONS.items():
            for name, cat, unit, base in COMMODITIES:
                price = round(base * rf * (1 + 0.02 * mi) + (len(name) % 3), 2)
                key = (region, name, unit)
                mom = round((price - prev[key]) / prev[key] * 100, 2) if key in prev else ""
                prev[key] = price
                category = onion_category if name == "Onions (red)" else cat
                monthly.append([m.isoformat(), region, category, name, unit, price, 12, mom])
    gap = []
    for m in months:
        for name, _, unit, _ in COMMODITIES:
            rows = [r for r in monthly if r[0] == m.isoformat() and r[3] == name]
            hi, lo = max(rows, key=lambda r: r[5]), min(rows, key=lambda r: r[5])
            gap.append([m.isoformat(), name, unit, len(rows), hi[5], lo[5], hi[1], lo[1],
                        round((hi[5] - lo[5]) / lo[5] * 100, 2)])
    return monthly, gap


def write(folder, months, onion_category):
    os.makedirs(os.path.join(OUT, folder), exist_ok=True)
    monthly, gap = build(months, onion_category)
    with open(os.path.join(OUT, folder, "gold_monthly_prices.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["month", "region", "category", "commodity", "unit", "avg_price_php", "n_obs", "mom_pct_change"])
        w.writerows(monthly)
    with open(os.path.join(OUT, folder, "gold_regional_price_gap.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["month", "commodity", "unit", "n_regions", "max_price_php", "min_price_php",
                    "priciest_region", "cheapest_region", "gap_pct"])
        w.writerows(gap)
    print(folder, len(monthly), "monthly rows,", len(gap), "gap rows")


if __name__ == "__main__":
    ms = [date(2026, m, 1) for m in range(1, 7)]
    write("load1", ms[:4], "vegetables and fruits")
    write("load2", ms, "spices and condiments")
