FROM apache/airflow:2.10.5-python3.11
# dbt lives in its own virtualenv so it can't conflict with Airflow's dependencies
RUN python -m venv /home/airflow/dbt_venv \
 && /home/airflow/dbt_venv/bin/pip install --no-cache-dir "dbt-core==1.8.8" "dbt-snowflake~=1.8.0"
