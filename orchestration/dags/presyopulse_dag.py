from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.bash import BashOperator
from airflow.sensors.filesystem import FileSensor

PY = "/home/airflow/dbt_venv/bin/python"
DBT = "/home/airflow/dbt_venv/bin/dbt"

default_args = {"owner": "clark", "retries": 2, "retry_delay": timedelta(minutes=2)}

with DAG(
    dag_id="presyopulse_pipeline",
    start_date=datetime(2026, 1, 1),
    schedule=None,            # trigger manually; use "@daily" to run on a schedule
    catchup=False,
    default_args=default_args,
    tags=["presyopulse"],
) as dag:
    wait_monthly = FileSensor(task_id="wait_for_monthly_export",
        filepath="/opt/airflow/data/gold_monthly_prices.csv",
        poke_interval=30, timeout=3600, mode="reschedule")
    wait_gap = FileSensor(task_id="wait_for_gap_export",
        filepath="/opt/airflow/data/gold_regional_price_gap.csv",
        poke_interval=30, timeout=3600, mode="reschedule")

    load_raw = BashOperator(task_id="load_raw_to_snowflake",
        bash_command=f"cd /opt/airflow/scripts && {PY} load_raw.py")

    dbt_build = BashOperator(task_id="dbt_build",
        bash_command=f"cd /opt/airflow/dbt && {DBT} build --profiles-dir /opt/airflow/dbt_profiles")

    reconcile = BashOperator(task_id="reconcile_row_counts",
        bash_command=f"cd /opt/airflow/scripts && {PY} check_counts.py")

    [wait_monthly, wait_gap] >> load_raw >> dbt_build >> reconcile
