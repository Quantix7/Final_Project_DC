import os
import sys
import logging
from datetime import datetime, timedelta
from airflow import DAG

try:
    from airflow.providers.standard.operators.python import PythonOperator
except ImportError:
    from airflow.operators.python import PythonOperator

# Make sure Airflow can find the src/ folder
PROJECT_DIR = os.path.dirname(os.path.realpath(__file__))
if PROJECT_DIR not in sys.path:
    sys.path.insert(0, PROJECT_DIR)

from src.scraper import run_scraper
from src.cleaner import run_cleaner
from src.loader import run_loader


def scrape_task():
    logging.info("Starting scraping task...")
    count = run_scraper(target_count=260)
    logging.info(f"Scraping finished. Collected {count} raw items.")
    if count == 0:
        raise ValueError("Scraper returned 0 items.")


def clean_task():
    logging.info("Starting cleaning task...")
    count = run_cleaner()
    logging.info(f"Cleaning finished. Clean records: {count}.")


def load_task():
    logging.info("Starting loading task...")
    total = run_loader()
    logging.info(f"Loading finished. Total rows in output.db: {total}.")


default_args = {
    "owner": "student",
    "depends_on_past": False,
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
}

with DAG(
    dag_id="viled_products_pipeline",
    default_args=default_args,
    description="Daily data pipeline for Viled.kz products (scrape -> clean -> load)",
    schedule="@daily",
    start_date=datetime(2026, 12, 1),
    catchup=False,
    tags=["final_project", "viled"],
) as dag:

    t1 = PythonOperator(
        task_id="scrape_viled",
        python_callable=scrape_task,
    )

    t2 = PythonOperator(
        task_id="clean_viled",
        python_callable=clean_task,
    )

    t3 = PythonOperator(
        task_id="load_to_sqlite",
        python_callable=load_task,
    )

    t1 >> t2 >> t3
