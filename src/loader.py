import os
import sqlite3
import logging
import pandas as pd

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLEAN_FILE = os.path.join(BASE_DIR, "data", "cleaned_products.csv")
DB_FILE = os.path.join(BASE_DIR, "data", "output.db")
SCHEMA_FILE = os.path.join(BASE_DIR, "schema.sql")


def run_loader():
    if not os.path.exists(CLEAN_FILE):
        raise FileNotFoundError(f"Cleaned file not found: {CLEAN_FILE}")

    df = pd.read_csv(CLEAN_FILE)
    logging.info(f"Loaded {len(df)} cleaned records from CSV")

    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()

    with open(SCHEMA_FILE, "r", encoding="utf-8") as f:
        cur.executescript(f.read())

    rows = []
    for _, row in df.iterrows():
        old_price = None if pd.isna(row["old_price_kzt"]) else int(row["old_price_kzt"])
        rows.append((
            int(row["item_id"]),
            str(row["brand"]),
            str(row["title"]),
            int(row["price_kzt"]),
            old_price,
            int(row["discount_percent"]),
            str(row["url"]),
            str(row["scraped_at"]),
        ))

    cur.executemany(
        """
        INSERT OR REPLACE INTO products
        (item_id, brand, title, price_kzt, old_price_kzt, discount_percent, url, scraped_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        rows,
    )
    conn.commit()

    cur.execute("SELECT COUNT(*) FROM products")
    total_in_db = cur.fetchone()[0]
    conn.close()

    logging.info(f"Inserted/updated {len(rows)} rows. Total rows in SQLite table: {total_in_db}")
    return total_in_db


if __name__ == "__main__":
    run_loader()
