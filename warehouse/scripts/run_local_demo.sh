#!/usr/bin/env bash
# Full local demo: load 1 -> build -> load 2 (category change) -> build -> verify SCD2.
set -euo pipefail
cd "$(dirname "$0")/.."
rm -f dbt/dev.duckdb
python scripts/make_sample_data.py
python scripts/load_sample_to_duckdb.py sample_data/load1
(cd dbt && dbt build --profiles-dir .)
sleep 2   # make sure snapshot timestamps differ
python scripts/load_sample_to_duckdb.py sample_data/load2
(cd dbt && dbt build --profiles-dir .)
python scripts/check_scd2.py
