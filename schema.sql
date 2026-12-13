CREATE TABLE IF NOT EXISTS products (
    item_id INTEGER PRIMARY KEY,
    brand TEXT NOT NULL,
    title TEXT NOT NULL,
    price_kzt INTEGER NOT NULL,
    old_price_kzt INTEGER,
    discount_percent INTEGER NOT NULL DEFAULT 0,
    url TEXT NOT NULL,
    scraped_at TEXT NOT NULL
);
