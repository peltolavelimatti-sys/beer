"""
Scraper for s-kaupat.fi beer products using Playwright.

Setup (run once):
    pip install playwright
    python -m playwright install chromium
"""

import json
import re
import time
from playwright.sync_api import sync_playwright

BASE_URL = "https://www.s-kaupat.fi/tuotteet/alkoholi-ja-virvoitusjuomat/oluet"


def parse_volume(name: str) -> float | None:
    patterns = [
        (r'(\d+)\s*x\s*(\d+(?:[.,]\d+)?)\s*ml', 'multi_ml'),
        (r'(\d+)\s*x\s*(\d+(?:[.,]\d+)?)\s*l\b', 'multi_l'),
        (r'(\d+(?:[.,]\d+)?)\s*l\b', 'liters'),
        (r'(\d+(?:[.,]\d+)?)\s*ml\b', 'ml'),
        (r'(\d+(?:[.,]\d+)?)\s*cl\b', 'cl'),
    ]
    for pattern, kind in patterns:
        m = re.search(pattern, name.lower())
        if m:
            if kind == 'multi_ml':
                return float(m.group(1)) * float(m.group(2).replace(',', '.'))
            if kind == 'multi_l':
                return float(m.group(1)) * float(m.group(2).replace(',', '.')) * 1000
            val = float(m.group(1).replace(',', '.'))
            if kind == 'liters': return val * 1000
            if kind == 'ml':     return val
            if kind == 'cl':     return val * 10
    return None


def extract_brand(name: str) -> str:
    words = name.strip().split()
    for word in words:
        # Skip pack size indicators: "6-pack", "24-pack", "4x330ml", bare numbers, "6x"
        if re.match(r'^\d+(-pack)?$', word, re.IGNORECASE):
            continue
        if re.match(r'^\d+[xX]', word):
            continue
        return word
    return "Unknown"


def scrape_all() -> list[dict]:
    all_products = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36"
        )

        # Load page 1 first to detect total number of pages
        print("Detecting total pages...")
        page.goto(BASE_URL, wait_until="networkidle", timeout=30000)
        time.sleep(2)

        # Find highest page number from pagination links
        page_links = page.query_selector_all('[data-test-id*="pagination"]')
        page_numbers = []
        for link in page_links:
            href = link.get_attribute("href") or ""
            m = re.search(r'page=(\d+)', href)
            if m:
                page_numbers.append(int(m.group(1)))
            elif link.inner_text().strip().isdigit():
                page_numbers.append(int(link.inner_text().strip()))
        total_pages = max(page_numbers) if page_numbers else 1
        print(f"Total pages detected: {total_pages}")

        for page_num in range(1, total_pages + 1):
            url = f"{BASE_URL}?page={page_num}"
            print(f"Scraping page {page_num}/{total_pages}...")
            page.goto(url, wait_until="networkidle", timeout=30000)
            time.sleep(1.5)

            articles = page.query_selector_all("article")
            if not articles:
                print("  No articles found, skipping.")
                continue

            print(f"  Found {len(articles)} products")

            for article in articles:
                name_el = article.query_selector('[data-test-id="product-card__productName"] span[title]')
                name = name_el.get_attribute("title").strip() if name_el else None
                if not name:
                    continue

                price_el = article.query_selector('[data-test-id="display-price"]')
                price_text = price_el.inner_text().strip() if price_el else ""
                m = re.search(r'(\d+[.,]\d+)', price_text)
                price = float(m.group(1).replace(',', '.')) if m else None

                ppl_el = article.query_selector('[data-test-id="product-price__comparisonPrice"] span[aria-hidden="true"]')
                ppl_text = ppl_el.inner_text().strip() if ppl_el else ""
                ppl_match = re.search(r'(\d+[.,]\d+)', ppl_text)
                price_per_liter = float(ppl_match.group(1).replace(',', '.')) if ppl_match else None

                volume_ml = parse_volume(name)
                brand = extract_brand(name)

                all_products.append({
                    "name": name,
                    "brand": brand,
                    "price_eur": price,
                    "volume_ml": volume_ml,
                    "price_per_liter": price_per_liter,
                })

            print(f"  Total so far: {len(all_products)}")

        browser.close()

    return all_products


if __name__ == "__main__":
    print("Starting scraper...")
    data = scrape_all()

    if not data:
        print("No products scraped.")
    else:
        with open("beers.json", "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print(f"Scraped {len(data)} products -> beers.json")
