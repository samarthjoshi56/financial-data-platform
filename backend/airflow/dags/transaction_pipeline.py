"""Optional Airflow DAG. Install Airflow in the orchestration environment only."""
from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.bash import BashOperator

with DAG(
    dag_id="synthetic_financial_transaction_batch",
    description="Generate and ingest a deterministic synthetic transaction batch",
    start_date=datetime(2026,1,1),
    schedule="@daily",
    catchup=False,
    default_args={"owner":"data-platform","retries":2,"retry_delay":timedelta(minutes=5)},
    tags=["portfolio","synthetic-data","etl"],
) as dag:
    generate = BashOperator(
        task_id="generate_synthetic_csv",
        bash_command="cd {{ var.value.project_backend_path }} && python -m app.generate --output data/daily_batch.csv --count 1000",
    )
    ingest = BashOperator(
        task_id="validate_and_ingest_csv",
        bash_command="cd {{ var.value.project_backend_path }} && python -m app.cli_ingest data/daily_batch.csv",
    )
    generate >> ingest
