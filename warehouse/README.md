# PH Economic Data Platform · Part 2: Snowflake Warehouse (Sari-Sari Star Schema)

Dimensional model (star schema with an SCD Type 2 dimension) on Snowflake, transformed with dbt.
Input: the gold tables from Part 1 (Databricks lakehouse).

## Architecture
```
Databricks gold ──CSV export──▶ Snowflake RAW ──dbt──▶ STAGING (views) ──▶ SNAPSHOTS (SCD2) ──▶ MARTS (star schema)
 (notebook 05)                  COPY INTO, stream+task   stg_* models       snap_commodity       dim_date  dim_region
                                                                                                  dim_commodity (SCD2)
                                                                                                  fact_monthly_price
                                                                                                  mart_regional_price_gap
```

## Star schema
```
            dim_date ─────┐
                          │
 dim_region ──────── fact_monthly_price ──────── dim_commodity (SCD Type 2)
                     avg_price_php, n_obs,        commodity_key, valid_from, valid_to,
                     mom_pct_change               category, is_current
```
Grain of the fact: one row per **month × region × commodity version**.

## Design decisions (know these for interviews)
| Decision | Why |
|---|---|
| `dim_commodity` is SCD Type 2 via a dbt snapshot on `category` | Keeps history when a commodity is reclassified instead of overwriting it |
| Fact table is incremental (append new months only) | New rows point at the dimension version current at load time, so old facts keep the old version (correct SCD2). Corrections/backfills use `dbt run --full-refresh` |
| Surrogate keys are `md5()` hashes | Deterministic, no sequences, identical on Snowflake and DuckDB |
| Staging = views, marts = tables | Cheap to rebuild; BI hits materialised tables |
| Separate LOADER / TRANSFORMER / ANALYST roles | Least privilege; analysts only read marts |
| XSMALL warehouse, 60 s auto-suspend, resource monitor | Cost control (credit cap, no idle compute) |
| Same dbt models run on DuckDB (dev/CI) and Snowflake (prod) | Fast, free tests; no cloud account needed for development |
| 4 singular tests + generic tests (unique, not_null, relationships) | Catches double loads, orphan keys, bad prices, broken SCD2 |

## What has been tested and what hasn't
- **Tested (locally on DuckDB):** all dbt models, snapshot, incremental fact, and 31 dbt tests pass, and
  `check_scd2.py` verifies the SCD2 behaviour on synthetic sample data.
- **NOT tested (needs your Snowflake account):** the `snowflake/*.sql` scripts (roles, stage, COPY INTO,
  stream, task) and the dbt run against Snowflake. If something errors, send me the message and I will fix it.

## Run locally (no cloud needed)
```bash
pip install -r requirements.txt
./scripts/run_local_demo.sh      # load 1 -> build -> load 2 (category change) -> build -> verify SCD2
```
The sample data is **synthetic** (`scripts/make_sample_data.py`). Do not report numbers from it.

## Run on Snowflake
1. Create the Snowflake trial account only when you are ready to do steps 2-6 in one sitting (30-day clock).
2. Run `snowflake/00_setup.sql` as ACCOUNTADMIN; grant the roles to your user.
3. In Databricks run notebook 05 (Part 1), download the two CSVs, rename them `gold_monthly_prices.csv` and `gold_regional_price_gap.csv`.
4. Upload them to the stage and run `snowflake/01_load_raw.sql`.
5. Copy `dbt/profiles.snowflake.yml.example` to `~/.dbt/profiles.yml`, set the env vars, then:
   ```bash
   pip install dbt-core dbt-snowflake
   cd dbt && dbt build
   ```
6. Optionally run `snowflake/02_streams_tasks.sql`, then **suspend the task** when done.
7. Take screenshots: dbt lineage graph (`dbt docs generate && dbt docs serve`), the star schema tables, a time-travel / SCD2 query.

## Results (fill in from YOUR Snowflake run)
| Metric | Value |
|---|---|
| Rows in `fact_monthly_price` | _ |
| Commodity versions in `dim_commodity` (SCD2) | _ |
| dbt tests passing | _ / _ |
| Credits used end to end | _ |
| `dbt build` runtime on XSMALL | _ |
