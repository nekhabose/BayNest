"""Best-effort Trulia scraper for 3-bedroom rentals.

Trulia (Zillow-owned) ships search results in a `__NEXT_DATA__` JSON blob.
We navigate the for-rent search per city and read that JSON. Same caveats as the
other browser scrapers: residential IP recommended, expect partial results,
honor the site ToS.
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
    slug = city.replace(" ", "_")
    return f"https://www.trulia.com/for_rent/{slug},{state}/3p_beds/"


def _extract(html: str) -> list:
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S)
    if not m:
        return []
    try:
        data = json.loads(m.group(1))
    except ValueError:
        return []

    # Walk the tree for a list of home cards (schema shifts over time).
    found = []

    def walk(node):
        if isinstance(node, dict):
            if node.get("__typename") in ("HOME", "SearchHome") or (
                    "bedrooms" in node and "location" in node):
                found.append(node)
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)

    walk(data)
    return found


def _g(node, *path, default=None):
    cur = node
    for p in path:
        if isinstance(cur, dict):
            cur = cur.get(p)
        else:
            return default
    return cur if cur is not None else default


def _normalize(rec: dict) -> dict:
    beds = _g(rec, "bedrooms", "formattedValue") or _g(rec, "bedrooms")
    baths = _g(rec, "bathrooms", "formattedValue") or _g(rec, "bathrooms")
    price = _g(rec, "price", "formattedPrice") or _g(rec, "price", "price")
    sqft = _g(rec, "floorSpace", "formattedDimension") or _g(rec, "livingArea")
    loc = rec.get("location", {}) if isinstance(rec.get("location"), dict) else {}
    return normalize(
        source="trulia",
        source_id=str(rec.get("url") or rec.get("id") or _g(loc, "fullLocation")),
        url=("https://www.trulia.com" + rec["url"]) if str(rec.get("url", "")).startswith("/")
            else rec.get("url"),
        address=_g(loc, "fullLocation") or _g(loc, "streetAddress"),
        city=_g(loc, "city"),
        state=_g(loc, "stateCode", default="CA"),
        zip_code=_g(loc, "zipCode"),
        latitude=_g(loc, "coordinates", "latitude") or _g(loc, "latitude"),
        longitude=_g(loc, "coordinates", "longitude") or _g(loc, "longitude"),
        bedrooms=beds,
        bathrooms=baths,
        price=price,
        square_feet=sqft,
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
                        print(f"  [trulia] {city}: blocked -- skipping")
                        polite_sleep(2)
                        continue
                    added = 0
                    for r in _extract(html):
                        n = _normalize(r)
                        beds = n["bedrooms"]
                        if beds not in (3, None) or not n["source_id"] or n["source_id"] in seen:
                            continue
                        seen.add(n["source_id"])
                        listings.append(n)
                        added += 1
                    print(f"  [trulia] {city}: +{added} (total {len(listings)})")
                except Exception as e:  # noqa: BLE001
                    print(f"  [trulia] {city}: error {e}")
                polite_sleep()
    except RuntimeError as e:
        print(f"  [trulia] {e}")
    return listings[:max_total]


if __name__ == "__main__":
    out = scrape(headless=False)
    print(f"Trulia returned {len(out)} listings")
