import os
import json
import logging
from datetime import datetime
from playwright.sync_api import sync_playwright

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
RAW_FILE = os.path.join(DATA_DIR, "raw_products.json")

START_URL = "https://viled.kz/men/collection/100"


def scroll_page(page, times=4):
    for _ in range(times):
        page.mouse.wheel(0, 2000)
        page.wait_for_timeout(1500)


def extract_cards(page):
    return page.eval_on_selector_all(
        "a[href^='/item/']",
        """els => {
            const seen = new Set();
            const res = [];
            for (const el of els) {
                const href = el.getAttribute('href');
                if (!href || seen.has(href)) continue;
                seen.add(href);
                const card = el.closest('div') || el;
                const text = card.innerText ? card.innerText.trim() : '';
                if (text) {
                    res.push({
                        url: 'https://viled.kz' + href,
                        raw_text: text
                    });
                }
            }
            return res;
        }"""
    )


def get_extra_category_urls(page):
    hrefs = page.eval_on_selector_all(
        "a[href]",
        "els => els.map(e => e.getAttribute('href'))"
    )
    skip_words = [
        "/item/", "#", "cart", "wishlist", "favorite",
        "login", "account", "search", "news", "brands"
    ]
    urls = []
    for h in hrefs:
        if not h:
            continue
        if not (h.startswith("/men/") or h.startswith("/women/")):
            continue
        if any(word in h.lower() for word in skip_words):
            continue
        full_url = "https://viled.kz" + h
        if full_url != START_URL and full_url not in urls:
            urls.append(full_url)
    return urls


def run_scraper(target_count=260):
    os.makedirs(DATA_DIR, exist_ok=True)
    items = {}
    scraped_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            ),
            viewport={"width": 1920, "height": 1080},
        )
        page = context.new_page()

        logging.info(f"Opening {START_URL}")
        page.goto(START_URL, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_timeout(4000)
        scroll_page(page, times=4)

        extra_urls = get_extra_category_urls(page)

        for card in extract_cards(page):
            items[card["url"]] = {
                "url": card["url"],
                "raw_text": card["raw_text"],
                "scraped_at": scraped_at,
            }
        logging.info(f"Page 1 collected: {len(items)} unique items")

        # Try pagination (?page=2, 3, ...)
        for page_num in range(2, 9):
            if len(items) >= target_count:
                break
            next_url = f"{START_URL}?page={page_num}"
            logging.info(f"Checking {next_url}")
            try:
                page.goto(next_url, wait_until="domcontentloaded", timeout=60000)
                page.wait_for_timeout(3500)
                scroll_page(page, times=3)
            except Exception as e:
                logging.warning(f"Failed to load {next_url}: {e}")
                break

            before = len(items)
            for card in extract_cards(page):
                if card["url"] not in items:
                    items[card["url"]] = {
                        "url": card["url"],
                        "raw_text": card["raw_text"],
                        "scraped_at": scraped_at,
                    }
            added = len(items) - before
            logging.info(f"Page {page_num}: +{added} new items (total: {len(items)})")
            if added == 0:
                break

        # If pagination did not reach target_count, collect from other catalog sections
        if len(items) < target_count:
            logging.info("Collecting additional items from other categories...")
            for cat_url in extra_urls[:12]:
                if len(items) >= target_count:
                    break
                try:
                    page.goto(cat_url, wait_until="domcontentloaded", timeout=60000)
                    page.wait_for_timeout(3500)
                    scroll_page(page, times=3)
                except Exception as e:
                    logging.warning(f"Skipping {cat_url}: {e}")
                    continue

                before = len(items)
                for card in extract_cards(page):
                    if card["url"] not in items:
                        items[card["url"]] = {
                            "url": card["url"],
                            "raw_text": card["raw_text"],
                            "scraped_at": scraped_at,
                        }
                added = len(items) - before
                logging.info(f"{cat_url}: +{added} new items (total: {len(items)})")

        browser.close()

    result_list = list(items.values())
    with open(RAW_FILE, "w", encoding="utf-8") as f:
        json.dump(result_list, f, ensure_ascii=False, indent=2)

    logging.info(f"Saved {len(result_list)} raw items to {RAW_FILE}")
    return len(result_list)


if __name__ == "__main__":
    run_scraper()
