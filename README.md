# VILED.kz Data Pipeline (Final Project)

## Website Description
Target website: **https://viled.kz/** (starting from `https://viled.kz/men/collection/100`).

VILED is a luxury fashion and accessories online store in Kazakhstan. Its product catalog is dynamically rendered with JavaScript, requiring a headless browser (Playwright) to load product cards, prices, discounts, pagination, and additional catalog sections.

## Project Structure
```text
viled_pipeline/
├── README.md
├── requirements.txt
├── schema.sql
├── airflow_dag.py
├── .gitignore
├── src/
│   ├── __init__.py
│   ├── scraper.py
│   ├── cleaner.py
│   └── loader.py
└── data/
    └── output.db
```

## Setup
It is recommended to use Python 3.11 or 3.12 in an isolated environment (conda or venv):

```bash
conda create -n viled_env python=3.11 -y
conda activate viled_env
pip install -r requirements.txt
playwright install chromium
```

Or with `venv`:
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
playwright install chromium
```

## How to Run Scraping & Pipeline Manually
Run each stage sequentially from the project root folder:

```bash
python src/scraper.py
python src/cleaner.py
python src/loader.py
```

## How to Run with Apache Airflow
Point Airflow's DAG folder to the project directory and launch Airflow locally:

```bash
export AIRFLOW_HOME=$(pwd)/airflow_home
export AIRFLOW__CORE__DAGS_FOLDER=$(pwd)
export AIRFLOW__CORE__LOAD_EXAMPLES=False
# On macOS, prevents fork crashes when running Playwright inside Airflow:
export OBJC_DISABLE_INITIALIZE_FORK_SAFETY=YES

airflow standalone
```

1. Open the Airflow Web UI at `http://localhost:8080` and log in with the credentials printed in the terminal.
2. Find the DAG `viled_products_pipeline`, unpause it, and click **Trigger DAG**.
3. Wait for all 3 tasks (`scrape_viled` -> `clean_viled` -> `load_to_sqlite`) to turn green and inspect the logs for each task.

## Expected Output
After a successful run, `data/output.db` is created with the `products` table containing 200+ cleaned records.

Verify the output in the terminal:
```bash
sqlite3 data/output.db "SELECT COUNT(*) FROM products;"
sqlite3 data/output.db "SELECT item_id, brand, title, price_kzt, old_price_kzt, discount_percent FROM products LIMIT 5;"
```

Example rows:
```text
430808|CARTIER|Магнитный держатель для карт Must|240000||0
429420|DOLCE&GABBANA|Шерстяной бомбер в клетку|2134200||0
426764|MAURO OTTAVIANI|Вязаное поло|288065|338900|15
```
