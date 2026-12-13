import os
import re
import json
import logging
import pandas as pd

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_FILE = os.path.join(BASE_DIR, "data", "raw_products.json")
CLEAN_FILE = os.path.join(BASE_DIR, "data", "cleaned_products.csv")

BADGE_WORDS = {"NEW", "SALE", "HIT", "ХИТ", "НОВИНКА", "ТОП", "EXCLUSIVE"}


def parse_price(text):
    digits = re.sub(r"\D", "", text)
    return int(digits) if digits else None


def parse_record(row):
    url = row.get("url", "").strip()
    raw_text = row.get("raw_text", "")
    scraped_at = row.get("scraped_at", "")

    match = re.search(r"/item/(\d+)", url)
    item_id = int(match.group(1)) if match else None

    clean_text = raw_text.replace("\xa0", " ")
    lines = [line.strip() for line in clean_text.split("\n") if line.strip()]

    price_lines = []
    discount_lines = []
    text_lines = []

    for line in lines:
        if "₸" in line or "тг" in line.lower():
            price_lines.append(line)
        elif "%" in line:
            discount_lines.append(line)
        elif line.upper() not in BADGE_WORDS:
            text_lines.append(line)

    price_kzt = parse_price(price_lines[0]) if len(price_lines) >= 1 else None
    old_price_kzt = parse_price(price_lines[1]) if len(price_lines) >= 2 else None

    if price_kzt and old_price_kzt and old_price_kzt < price_kzt:
        price_kzt, old_price_kzt = old_price_kzt, price_kzt

    discount_percent = None
    if discount_lines:
        discount_percent = parse_price(discount_lines[0])
    elif price_kzt and old_price_kzt and old_price_kzt > price_kzt:
        discount_percent = round((1 - price_kzt / old_price_kzt) * 100)

    brand = " ".join(text_lines[0].split()).upper() if len(text_lines) >= 1 else None
    title = " ".join(text_lines[1].split()) if len(text_lines) >= 2 else None

    return {
        "item_id": item_id,
        "brand": brand,
        "title": title,
        "price_kzt": price_kzt,
        "old_price_kzt": old_price_kzt,
        "discount_percent": discount_percent,
        "url": url,
        "scraped_at": scraped_at,
    }


def run_cleaner():
    if not os.path.exists(RAW_FILE):
        raise FileNotFoundError(f"Raw file not found: {RAW_FILE}")

    with open(RAW_FILE, "r", encoding="utf-8") as f:
        raw_data = json.load(f)

    logging.info(f"Loaded {len(raw_data)} raw records")

    if not raw_data:
        raise ValueError("Raw file is empty. Run scraper.py first.")

    parsed = [parse_record(row) for row in raw_data]
    df = pd.DataFrame(parsed)

    # Drop rows with missing required fields
    df = df.dropna(subset=["item_id", "brand", "title", "price_kzt"])
    df = df[df["price_kzt"] > 0]

    # Remove duplicates by product ID
    before_dedup = len(df)
    df = df.drop_duplicates(subset=["item_id"], keep="first")
    logging.info(f"Removed {before_dedup - len(df)} duplicate rows")

    # Handle missing values and convert types
    df["discount_percent"] = df["discount_percent"].fillna(0).astype(int)
    df["item_id"] = df["item_id"].astype(int)
    df["price_kzt"] = df["price_kzt"].astype(int)
    df["old_price_kzt"] = df["old_price_kzt"].astype("Int64")

    # Normalize text fields
    df["title"] = df["title"].str.strip()
    df["brand"] = df["brand"].str.strip()

    df.to_csv(CLEAN_FILE, index=False, encoding="utf-8")
    logging.info(f"Saved {len(df)} cleaned records to {CLEAN_FILE}")

    if len(df) < 200:
        logging.warning(f"Cleaned dataset has only {len(df)} rows (minimum required is 200)")

    return len(df)


if __name__ == "__main__":
    run_cleaner()
