# PH Economic Data Platform · Part 1: Databricks Lakehouse

Incremental medallion pipeline (bronze → silver → gold) on Databricks + Delta Lake, built on
the WFP Philippines food prices dataset (Humanitarian Data Exchange). The gold layer feeds a
Snowflake warehouse in Part 2.

## Architecture

```
 raw CSV (S3)        BRONZE                 SILVER                       GOLD
┌────────────┐  Auto Loader  ┌──────────┐  validate/type/dedupe  ┌─────────────────┐  ┌────────────────────────┐
│ WFP food   │ ───────────▶  │ all-str  │ ─────────────────────▶ │ typed, unique   │─▶│ gold_monthly_prices    │
│ prices CSV │  (new files)  │ + audit  │   MERGE (idempotent)   │ natural key     │  │ gold_regional_price_gap│
└────────────┘               │ cols     │            │           └─────────────────┘  └────────────────────────┘
                             └──────────┘            ▼
                                            silver_food_prices_rejected (quarantine + reason)
```

## Design decisions (know these for interviews)
| Decision | Why |
|---|---|
| Bronze stores everything as strings | Ingestion never fails on bad data; typing happens in silver |
| Auto Loader + `availableNow` trigger | Processes only new files, batch-style cost, checkpointed |
| Rejected rows go to a quarantine table | Bad data is visible and auditable, not silently dropped |
| Silver uses `MERGE` on a natural key | Re-running a load never creates duplicates (idempotent) |
| MoM change is NULL when a month is missing | A gap would otherwise produce a misleading % change |
| Logic in pure PySpark functions (`src/`) | Unit-testable without Databricks; notebooks only do I/O |

## Repo layout
```
src/lakehouse/transforms.py   pure PySpark transformations (tested)
src/lakehouse/config.py       catalog / schema / table names
notebooks/01_bronze_ingest.py ... 04_delta_features_demo.py   (Databricks source-format notebooks)
tests/test_transforms.py      7 unit tests
```

## Run the tests locally
```bash
pip install -r requirements-dev.txt     # needs Java 17+
pytest -q
```

## Run on Databricks
1. Download the Philippines food prices CSV from HDX (search "Philippines - Food Prices", WFP).
   Check the column names match: `date, admin1, admin2, market, category, commodity, unit, pricetype, price, usdprice`.
   If they differ, adjust `clean_food_prices` in `transforms.py`.
2. In Databricks, run `CREATE SCHEMA IF NOT EXISTS main.ph_economic; CREATE VOLUME IF NOT EXISTS main.ph_economic.raw;` in a SQL cell, then upload the CSV into a folder `wfp_food_prices` inside that Volume (Catalog > main > ph_economic > raw). On a paid workspace you can use an S3 path instead via the `raw_path` widget.
3. Import this repo into Databricks (Repos / Git folder). Confirm `CATALOG` in `config.py` exists in your workspace.
4. Run notebooks 01 → 02 → 03 (widgets default to the Volume path), then 04 for screenshots and 05 to export CSVs for Snowflake.
5. Schedule 01→03 as a Databricks Workflow (job with 3 dependent tasks).

## Results (my Databricks run)
| Metric | Value |
|---|---|
| Raw rows ingested (bronze) | 250,081 |
| Valid rows (silver) | 250,081 |
| Rejected rows on the real data | 0 (the WFP file is clean) |
| Quarantine test | 5-row file with 1 good row and 4 bad rows: 4 rows rejected, one per reason |
| Duplicates removed | 0 |
| Gold rows | 87,682 monthly, 6,802 regional gaps |
| Coverage | 2000-01 to 2026-11, 17 regions, 108 markets, 73 commodities |
