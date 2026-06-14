<div align="center">

# 🪺 BayNest

### Bay Area 3-Bedroom Rental Aggregator

*Scrape → Store → Serve → Browse → Export — the whole pipeline for finding 3-bed
rentals across the Bay Area and its 1-hour commute ring (out to Livermore).*

**Craigslist + RentCast + Zillow/Apartments/Trulia ·  SQLite ·  Flask API ·  React UI ·  Excel export**

</div>

---

## What it is

BayNest pulls real 3-bedroom rental listings from multiple platforms, normalizes
them into one schema, stores them in **SQLite**, exposes them through a **Flask**
JSON API, and lets you browse/filter/sort them in a polished **React** UI — with
one-click export to a formatted **Excel** workbook.

> **Ships ready to use.** The database comes pre-seeded with **320 real
> 3-bedroom listings** pulled live from Craigslist across San Francisco, the
> Peninsula, South Bay, East Bay, Tri-Valley, and North Bay. Every row links to a
> real listing — nothing is fabricated. Re-run the scrapers any time to refresh
> or grow the dataset.

**Current snapshot:** 320 listings · avg rent **$4,493/mo** · range **$985 – $17,950** · 7 regions.

---

## Features

- 🔎 **Live filtering** — search text, city, source, min/max rent, min square feet
- ↕️ **Sort** — by rent, square feet, $/sq ft, bedrooms, region, city, or date added (asc/desc), via dropdown *or* clickable table headers
- 📊 **At-a-glance stats** — totals, averages, rent range, plus an avg-rent-by-region bar chart
- 🗂️ **One schema, many sources** — Craigslist, RentCast, Zillow, Apartments.com, Trulia all normalize into the same `listings` table
- 💰 **Income-requirement detection** — parses "3x rent", Section 8 / BMR / income-restricted language; flags whether income info was actually retrieved
- 📥 **Excel export** — formatted workbook with a Summary sheet + a filterable, frozen-header Listings table
- ♻️ **Idempotent scraping** — upserts on `(source, source_id)`, so re-runs refresh rows instead of duplicating

---

## ⚠️ A note on data sources (please read)

Rental portals are **not** equally scrapable. BayNest is honest about this:

| Source | Status | Notes |
|--------|--------|-------|
| **Craigslist** | ✅ **Reliable** | Serves real HTML to plain HTTP — no browser, no API key. **This is what fills the shipped DB.** |
| **RentCast API** | ✅ **Reliable (key)** | A legit rental-data API. Free tier ≈ 50 calls/mo. Set `RENTCAST_API_KEY`. |
| **Zillow** | ⚠️ Best-effort | Aggressive bot detection + datacenter-IP bans. Playwright scraper included; run from a **residential IP**. |
| **Apartments.com** | ⚠️ Best-effort | Returned **HTTP 403** from our test env. Playwright scraper included; partial results expected. |
| **Trulia** | ⚠️ Best-effort | Same family as Zillow; `__NEXT_DATA__` parser included, expect partial results. |
| Zumper | ❌ JS-only | Listings render client-side; a simple fetch returns nothing. |

**Why some fields are sparse:** Craigslist *search cards* don't include square
footage or income terms — those live on each listing's **detail page**. The
schema captures them, `income_requirement_found` flags whether income info was
retrieved, and `scrapers/craigslist.py::enrich_existing()` backfills sqft / baths
/ income by visiting detail pages on demand.

**Legal:** respect each site's Terms of Service and `robots.txt`. The best-effort
scrapers use polite delays and a real user-agent. Use responsibly and at your own
risk; this project is for personal research.

---

## Architecture

```
                         ┌─────────────────────────────────────────┐
   Craigslist ─┐         │  scrapers/  →  models.normalize()        │
   RentCast  ──┤  fetch  │     ↓                                    │
   Zillow    ──┼────────►│  db.upsert_many()  →  SQLite (rentals.db)│
   Apartments ─┤         └───────────────┬─────────────────────────┘
   Trulia    ──┘                         │
                                         │  db.query_listings() / stats()
                              ┌──────────▼──────────┐      ┌──────────────┐
                              │  Flask API (:5001)  │◄────►│ export_excel │→ .xlsx
                              │  /api/listings      │      └──────────────┘
                              │  /api/stats /export │
                              └──────────┬──────────┘
                                         │  /api proxy
                              ┌──────────▼──────────┐
                              │  React UI (:5173)   │
                              │  filters · sort ·   │
                              │  chart · table      │
                              └─────────────────────┘
```

---

## Project layout

```
baynest/
├── backend/
│   ├── config.py            # cities, target counts, API keys, polite-scrape settings
│   ├── db.py                # SQLite schema + query/stats/upsert layer
│   ├── models.py            # normalization: regions, income detection, price/sqft
│   ├── app.py               # Flask API (/api/listings, /api/stats, /api/export)
│   ├── export_excel.py      # openpyxl workbook (Summary + Listings table)
│   ├── seed_loader.py       # load pre-fetched listing JSON into the DB
│   ├── requirements.txt
│   └── scrapers/
│       ├── craigslist.py    # ✅ reliable (requests) + detail-page enrichment
│       ├── rentcast.py      # ✅ RentCast API client (needs key)
│       ├── zillow.py        # ⚠️ Playwright, best-effort
│       ├── apartments.py    # ⚠️ Playwright, best-effort
│       ├── trulia.py        # ⚠️ Playwright, best-effort
│       ├── base.py          # shared Playwright/browser helpers
│       └── run_all.py       # orchestrator → stores into SQLite
├── frontend/
│   ├── index.html
│   ├── vite.config.js       # dev server + /api proxy → :5001
│   ├── package.json
│   └── src/
│       ├── App.jsx
│       ├── api.js
│       ├── styles.css
│       └── components/      # StatsBar · Filters · ListingTable · RegionChart
├── data/
│   ├── rentals.db           # SQLite (pre-seeded, 320 rows)  [git-ignored]
│   ├── bay_area_3bed_rentals.xlsx  [git-ignored]
│   └── seed/                # real fetched JSON used to seed the DB  [committed]
├── start.sh                 # launch API + UI together
└── README.md
```

---

## Quick start

### Prerequisites
- **Python** 3.10+
- **Node** 18+

### 1 · Backend

```bash
cd backend
pip install -r requirements.txt
playwright install chromium      # only needed for the browser scrapers

python app.py                    # → http://localhost:5001
```

The DB ships seeded, so the API has data immediately.

### 2 · Frontend

```bash
cd frontend
npm install
npm run dev                      # → http://localhost:5173
```

Open **http://localhost:5173**. Vite proxies `/api` to Flask on `:5001`.

### Or run both at once

```bash
./start.sh
```

Stop everything later with: `pkill -f "python3 app.py"; pkill -f vite`

---

## Refreshing / growing the dataset

```bash
cd backend

# All working sources (Craigslist always; RentCast if key is set):
python -m scrapers.run_all

# Specific sources:
python -m scrapers.run_all --sources craigslist
python -m scrapers.run_all --sources zillow apartments --no-headless   # watch the browser

# Add the reliable API backbone:
export RENTCAST_API_KEY="your_key"      # https://www.rentcast.io/api
python -m scrapers.run_all --sources rentcast craigslist

# Backfill sqft / baths / income from Craigslist detail pages:
python -c "from scrapers.craigslist import enrich_existing; enrich_existing(limit=100)"

# Re-export the Excel workbook after scraping:
python export_excel.py
```

> The sandbox/CI shell may have no outbound network — run scrapers on your own
> machine (ideally a residential connection for the browser-based sources).

---

## API reference

Base URL: `http://localhost:5001`

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/health` | GET | Liveness check |
| `/api/listings` | GET | Filtered, sorted listings (see params below) |
| `/api/stats` | GET | Totals, averages, counts by source & city |
| `/api/export` | GET | Downloads the generated Excel workbook |

**`/api/listings` query params**

| Param | Type | Example | Meaning |
|-------|------|---------|---------|
| `city` | string | `Oakland` | Exact city match (case-insensitive) |
| `source` | string | `craigslist` | Filter by data source |
| `min_price` / `max_price` | int | `3000` | Monthly rent bounds |
| `min_sqft` | int | `1000` | Minimum square feet |
| `bedrooms` | int | `3` | Bedroom count |
| `income_restricted` | bool | `true` | Only affordable / income-capped units |
| `search` | string | `bart` | Matches address / description / city |
| `sort` | enum | `price` | `price · square_feet · price_per_sqft · bedrooms · region · city · scraped_at` |
| `desc` | bool | `true` | Descending order |
| `limit` | int | `500` | Max rows |

---

## Data model — SQLite `listings`

| Column | Notes |
|--------|-------|
| `source`, `source_id`, `url` | Provenance; unique on `(source, source_id)` |
| `address`, `city`, `state`, `zip`, `region` | Region ∈ SF / Peninsula / South Bay / East Bay / Tri-Valley / North Bay |
| `latitude`, `longitude` | When provided by the source |
| `bedrooms`, `bathrooms` | |
| `price`, `square_feet`, `price_per_sqft` | `price_per_sqft` computed when both present |
| `property_type` | |
| `income_requirement` | e.g. `"3x rent"`, `"income restricted"` |
| `income_requirement_found` | 1 if income info was retrieved, else 0 |
| `income_restricted` | 1 if affordable / income-capped |
| `pet_policy`, `parking`, `available_date`, `amenities` | `amenities` = JSON array |
| `description`, `listed_date`, `scraped_at`, `raw_json` | `raw_json` keeps the original record |

---

## Troubleshooting

- **UI loads but no listings** → confirm Flask is up: `curl localhost:5001/api/health`. The banner in the UI also tells you.
- **Empty on first paint** → hard-refresh once; the first render races the API by a moment.
- **Browser scrapers return little/nothing** → expected from datacenter IPs; run from a residential connection, try `--no-headless` to watch for CAPTCHAs.
- **`playwright` import error** → `pip install playwright && playwright install chromium`.
- **Excel won't generate** → `pip install openpyxl`.

---

## Roadmap ideas

- 🗺️ Leaflet map view (lat/lng already in the schema)
- 🔁 Scheduled refresh + "new since last run" badges
- 🏙️ Broaden beyond 3-bed (the schema and `bedrooms` sort already support it)
- 📈 Price-history tracking via the `raw_json` + `scraped_at` columns

---

<div align="center">
<sub>BayNest · personal research tool · respect each source's Terms of Service</sub>
</div>
