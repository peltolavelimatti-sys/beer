# 🍺 Beer Price Tracker

Price comparison dashboard for beers on **s-kaupat.fi**.

## Setup

```bash
pip install -r requirements.txt
```

## Run

```bash
streamlit run dashboard.py
```

Then click **"🔄 Scrape fresh data"** in the dashboard to pull live data from s-kaupat.fi.

## Files

| File | Purpose |
|---|---|
| `scraper.py` | Scrapes product name, price, volume, brand from s-kaupat.fi |
| `dashboard.py` | Streamlit dashboard with charts and filters |
| `beers.json` | Cached scraped data (auto-generated) |

## Notes

- Scraper respects the site with a ~0.8s delay between pages
- The dashboard caches data — click "Scrape fresh data" to refresh
- Price per litre is calculated from price ÷ volume
