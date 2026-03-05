from playwright.sync_api import sync_playwright
import time

URL = "https://www.s-kaupat.fi/tuotteet/alkoholi-ja-virvoitusjuomat/oluet"

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(
        user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36"
    )
    page.goto(URL, wait_until="networkidle", timeout=30000)
    time.sleep(3)

    # Print all pagination-related elements
    print("=== PAGINATION ELEMENTS ===")
    for sel in ['[data-test-id*="pagination"]', '[aria-label*="page"]', '[aria-label*="sivu"]',
                'nav', '[class*="pagination"]', '[class*="Pagination"]',
                'a[href*="page"]', 'button[aria-label]']:
        els = page.query_selector_all(sel)
        for el in els[:3]:
            print(f"  [{sel}] text='{el.inner_text().strip()[:60]}' aria-label='{el.get_attribute('aria-label')}' href='{el.get_attribute('href')}'")

    browser.close()
