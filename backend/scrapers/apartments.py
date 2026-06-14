"""Best-effort Apartments.com scraper for 3-bedroom rentals.

Apartments.com embeds structured listings as JSON-LD (`@type: ItemList`) plus
per-card data in the DOM. We read the JSON-LD first and fall back to parsing
`article.placard` cards. Income / affordability language is captured from the
card text so the income-requirement fields get populated. Honor the site ToS.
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
    slug = f"{city.lower().replace(' ', '-')}-{state.lower()}"
    return f"https://www.apartments.com/{slug}/3-bedrooms/"


def _from_jsonld(html: str) -> list:
    out = []
    for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', html, re.S):
        try:
            data = json.loads(m.group(1))
        except ValueError:
            continue
        items = data.get("about") if isinstance(data, dict) else None
        if isinstance(items, list):
            out.extend(items)
    return out


def _parse_card(card_html: str) -> dict | None:
    def grab(pattern):
        m = re.search(pattern, card_html, re.S)
        return m.group(1).strip() if m else None

    url = grab(r'data-url="([^"]+)"') or grab(r'href="(https://www\.apartments\.com/[^"]+)"')
    name = grab(r'class="property-title"[^>]*title="([^"]+)"') or grab(r'js-placardTitle[^>]*>([^<]+)<')
    address = grab(r'class="property-address[^"]*"[^>]*title="([^"]+)"')
    price = grab(r'class="property-pricing"[^>]*>([^<]+)<') or grab(r'class="price-range"[^>]*>([^<]+)<')
    beds = grab(r'class="property-beds"[^>]*>([^<]+)<')
    if not (url or name):
        return None
    return {"url": url, "name": name, "address": address, "price": price, "beds": beds,
            "text": re.sub(r"<[^>]+>", " ", card_html)}


def _normalize_jsonld(item: dict, city: str, state: str) -> dict:
    addr = item.get("address", {}) if isinstance(item.get("address"), dict) else {}
    geo = item.get("geo", {}) if isinstance(item.get("geo"), dict) else {}
    return normalize(
        source="apartments",
        source_id=item.get("url") or item.get("name"),
        url=item.get("url"),
        address=addr.get("streetAddress") or item.get("name"),
        city=addr.get("addressLocality") or city,
        state=addr.get("addressRegion") or state,
        zip_code=addr.get("postalCode"),
        latitude=geo.get("latitude"),
        longitude=geo.get("longitude"),
        bedrooms=3,
        description=item.get("description"),
        income_text=item.get("description"),
        raw=item,
    )


def _normalize_card(card: dict, city: str, state: str) -> dict:
    return normalize(
        source="apartments",
        source_id=card.get("url") or card.get("name"),
        url=card.get("url"),
        address=card.get("address") or card.get("name"),
        city=city,
        state=state,
        bedrooms=3,
        price=card.get("price"),
        description=card.get("text"),
        income_text=card.get("text"),
        raw=card,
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
                        print(f"  [apartments] {city}: blocked -- skipping")
                        polite_sleep(2)
                        continue

                    norm = [_normalize_jsonld(i, city, state) for i in _from_jsonld(html)]
                    if not norm:
                        cards = re.findall(r'<article[^>]*class="[^"]*placard[^"]*".*?</article>',
                                           html, re.S)
                        norm = [_normalize_card(c, city, state)
                                for c in (_parse_card(ch) for ch in cards) if c]

                    added = 0
                    for n in norm:
                        if not n["source_id"] or n["source_id"] in seen:
                            continue
                        seen.add(n["source_id"])
                        listings.append(n)
                        added += 1
                    print(f"  [apartments] {city}: +{added} (total {len(listings)})")
                except Exception as e:  # noqa: BLE001
                    print(f"  [apartments] {city}: error {e}")
                polite_sleep()
    except RuntimeError as e:
        print(f"  [apartments] {e}")
    return listings[:max_total]


if __name__ == "__main__":
    out = scrape(headless=False)
    print(f"Apartments.com returned {len(out)} listings")
