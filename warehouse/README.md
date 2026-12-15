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
## Tested
- Locally on DuckDB: models, snapshot, incremental fact and the SCD2 check (`scripts/check_scd2.py`).
- On Snowflake: `dbt build` ran end to end and all 31 checks passed (23 data tests plus models and snapshot).
  Row counts reconcile with the Databricks gold tables.

## Run locally (no cloud needed)
    pip install -r requirements.txt
    ./scripts/run_local_demo.sh
The sample data is synthetic (`scripts/make_sample_data.py`). Do not report numbers from it.

## Run on Snowflake
1. Create a Snowflake trial account (30 days).
2. Run `snowflake/00_setup.sql` (Snowsight runs one statement at a time, see the comments in the file).
3. Run Databricks notebook 05 and download the two gold CSVs, renamed `gold_monthly_prices.csv` and `gold_regional_price_gap.csv`.
4. Run `snowflake/01_load_raw.sql` and upload the CSVs to `GOLD_STAGE`.
5. Create a key pair and a service user for dbt:
       openssl genrsa 2048 | openssl pkcs8 -topk8 -inform PEM -out rsa_key.p8 -nocrypt
       openssl rsa -in rsa_key.p8 -pubout -out rsa_key.pub
   then in Snowsight: `CREATE USER DBT_USER TYPE = SERVICE DEFAULT_ROLE = TRANSFORMER DEFAULT_WAREHOUSE = COMPUTE_WH RSA_PUBLIC_KEY = '<key body>';`
   and `GRANT ROLE TRANSFORMER TO USER DBT_USER;` (never commit the private key).
6. Copy `dbt/profiles.snowflake.yml.example` to `~/.dbt/profiles.yml` and fill it in.
7. `cd dbt && dbt build --profiles-dir ~/.dbt`

## Results (my Snowflake run)
| Metric | Value |
|---|---|
| Rows in `fact_monthly_price` | 87,682 |
| Rows in `mart_regional_price_gap` | 6,802 |
| `dim_commodity` / `dim_region` / `dim_date` | 70 / 17 / 321 |
| dbt checks passing | 31 / 31 (23 data tests) |
| `dbt build` runtime | about 24 s on an X-Small warehouse |