"""Best-effort Zillow scraper for 3-bedroom rentals.

Zillow renders search results from a JSON blob embedded in the page
(`__NEXT_DATA__`) and via its `searchQueryState` API. We navigate the rentals
search URL per city, read the embedded JSON, and normalize. Zillow blocks
datacenter IPs aggressively -- expect to run this from a residential IP, and
expect partial results. This respects polite delays; honor Zillow's ToS.
"""
import json
import re
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))
from config import BAY_AREA_CITIES
from models import normalize
from scrapers.base import browser_page, looks_blocked, polite_sleep


def _search_url(city: str, state: str) -> str:
    slug = city.lower().replace(" ", "-")
    return (f"https://www.zillow.com/{slug}-{state.lower()}/rentals/"
            "3-bedrooms/?searchQueryState="
            '{"filterState":{"beds":{"min":3,"max":3},"fr":{"value":true},'
            '"fsba":{"value":false},"fsbo":{"value":false},"nc":{"value":false},'
            '"cmsn":{"value":false},"auc":{"value":false},"fore":{"value":false}}}')


def _extract_listings(html: str) -> list:
    """Pull listing records out of Zillow's embedded JSON."""
    records = []
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S)
    if m:
        try:
            data = json.loads(m.group(1))
            search = (data.get("props", {}).get("pageProps", {})
                          .get("searchPageState", {}))
            cat = search.get("cat1", search)
            results = (cat.get("searchResults", {}).get("listResults", [])
                       or cat.get("searchResults", {}).get("mapResults", []))
            records.extend(results)
        except (ValueError, AttributeError):
            pass
    # Fallback: inline list state JSON.
    if not records:
        for m in re.finditer(r'"listResults":(\[.*?\])\s*,\s*"resultsHash"', html, re.S):
            try:
                records.extend(json.loads(m.group(1)))
                break
            except ValueError:
                continue
    return records


def _normalize(rec: dict) -> dict:
    hd = rec.get("hdpData", {}).get("homeInfo", {}) if isinstance(rec.get("hdpData"), dict) else {}
    price = rec.get("unformattedPrice") or hd.get("price")
    if not price and rec.get("price"):
        price = re.sub(r"[^\d]", "", str(rec["price"]).split("+")[0])
    return normalize(
        source="zillow",
        source_id=str(rec.get("id") or rec.get("zpid") or hd.get("zpid") or rec.get("detailUrl")),
        url=("https://www.zillow.com" + rec["detailUrl"]) if rec.get("detailUrl", "").startswith("/")
            else rec.get("detailUrl"),
        address=rec.get("address") or hd.get("streetAddress"),
        city=rec.get("addressCity") or hd.get("city"),
        state=rec.get("addressState") or hd.get("state", "CA"),
        zip_code=rec.get("addressZipcode") or hd.get("zipcode"),
        latitude=(rec.get("latLong") or {}).get("latitude") or hd.get("latitude"),
        longitude=(rec.get("latLong") or {}).get("longitude") or hd.get("longitude"),
        bedrooms=rec.get("beds") or hd.get("bedrooms"),
        bathrooms=rec.get("baths") or hd.get("bathrooms"),
        price=price,
        square_feet=rec.get("area") or hd.get("livingArea"),
        property_type=hd.get("homeType"),
        raw=rec,
    )


def scrape(max_total: int = 200, headless: bool = True) -> list:
    listings, seen = [], set()
    try:
        with browser_page(headless=headless) as page:
            for city, state in BAY_AREA_CITIES:
                if len(listings) >= max_total:
                    break
                try:
                    page.goto(_search_url(city, state), timeout=45000,
                              wait_until="domcontentloaded")
                    polite_sleep()
                    html = page.content()
                    if looks_blocked(html):
                        print(f"  [zillow] {city}: blocked / captcha wall -- skipping")
                        polite_sleep(2)
                        continue
                    recs = _extract_listings(html)
                    added = 0
                    for r in recs:
                        n = _normalize(r)
                        if n["bedrooms"] != 3 or n["source_id"] in seen:
                            continue
                        seen.add(n["source_id"])
                        listings.append(n)
                        added += 1
                    print(f"  [zillow] {city}: +{added} (total {len(listings)})")
                except Exception as e:  # noqa: BLE001 -- keep going on any per-city error
                    print(f"  [zillow] {city}: error {e}")
                polite_sleep()
    except RuntimeError as e:
        print(f"  [zillow] {e}")
    return listings[:max_total]


if __name__ == "__main__":
    out = scrape(headless=False)
    print(f"Zillow returned {len(out)} listings")
