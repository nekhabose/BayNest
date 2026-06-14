"""Craigslist scraper for 3-bedroom Bay Area rentals.

Unlike Zillow/Apartments/Trulia, Craigslist serves real listing HTML to plain
HTTP clients, so this scraper is reliable and reproducible (no headless browser
needed). It sweeps every SF Bay subregion, parses the result cards, and keeps
3-bedroom units. This is the source that actually populated the shipped DB.

Subregions: eby=East Bay, sby=South Bay, pen=Peninsula, sfc=San Francisco,
nby=North Bay.
"""
import re
import sys
import time
from pathlib import Path

import requests

sys.path.append(str(Path(__file__).resolve().parent.parent))
from config import REQUEST_DELAY_SECONDS, USER_AGENT
from models import normalize

SUBREGIONS = ["eby", "sby", "pen", "sfc", "nby"]
BASE = "https://sfbay.craigslist.org"

# Match a 3-bedroom signal in a title: "3br", "3 bd", "3-bed", "3x2", "3 bedroom".
THREE_BED_RE = re.compile(r"\b3\s*[\-/ ]?\s*(?:b(?:r|d|ed)|bedroom|bdr|x)", re.I)
OTHER_BED_RE = re.compile(r"\b([1245678]|one|two|four|five|six)\s*[\-/ ]?\s*(?:br|bd|bed)", re.I)


def is_three_bed(title: str, beds) -> bool:
    if beds == 3:
        return True
    if beds is not None:
        return False
    if not title:
        return False
    return bool(THREE_BED_RE.search(title)) and not OTHER_BED_RE.search(title)


def _parse_results(html: str, subregion: str) -> list:
    """Parse Craigslist gallery cards out of the search HTML."""
    out = []
    # Each result is an <li class="cl-static-search-result" ...> or anchor block.
    for m in re.finditer(
            r'<a[^>]+href="(https://sfbay\.craigslist\.org/' + subregion +
            r'/apa/[^"]+)"[^>]*>(.*?)</a>', html, re.S):
        url, inner = m.group(1), m.group(2)
        title_m = re.search(r'title="([^"]+)"', m.group(0)) or \
            re.search(r'<div class="title">([^<]+)</div>', inner)
        title = title_m.group(1).strip() if title_m else re.sub(r"<[^>]+>", " ", inner).strip()
        price_m = re.search(r'\$([\d,]+)', inner)
        price = price_m.group(1).replace(",", "") if price_m else None
        loc_m = re.search(r'<div class="location">([^<]+)</div>', inner)
        location = loc_m.group(1).strip() if loc_m else None
        out.append({"url": url, "title": title, "price": price, "location": location})
    return out


def enrich_detail(url: str) -> dict:
    """Fetch a listing's detail page for sqft / income / bath fields the search
    card omits. Returns a partial dict of {square_feet, bathrooms, income_text,
    available_date}. Safe to call best-effort; returns {} on any failure."""
    try:
        resp = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=30)
        resp.raise_for_status()
        html = resp.text
    except requests.RequestException:
        return {}
    out = {}
    sqft = re.search(r'(\d{3,5})\s*ft<sup>2</sup>', html) or re.search(r'(\d{3,5})\s*ft2', html)
    if sqft:
        out["square_feet"] = int(sqft.group(1))
    bath = re.search(r'(\d(?:\.\d)?)\s*Ba', html) or re.search(r'/\s*(\d(?:\.\d)?)\s*ba', html, re.I)
    if bath:
        out["bathrooms"] = bath.group(1)
    body = re.search(r'<section id="postingbody">(.*?)</section>', html, re.S)
    if body:
        out["income_text"] = re.sub(r"<[^>]+>", " ", body.group(1))[:4000]
    avail = re.search(r'available\s+(\w+\s+\d{1,2})', html, re.I)
    if avail:
        out["available_date"] = avail.group(1)
    return out


def enrich_existing(limit: int = 100):
    """Backfill sqft/bath/income for stored craigslist rows lacking square footage."""
    import sys as _sys
    from pathlib import Path as _Path
    _sys.path.append(str(_Path(__file__).resolve().parent.parent))
    from db import get_conn, upsert_listing, query_listings
    from models import detect_income_requirement
    rows = [r for r in query_listings({"source": "craigslist", "limit": 5000})
            if not r.get("square_feet")][:limit]
    updated = 0
    for r in rows:
        d = enrich_detail(r["url"])
        if not d:
            time.sleep(REQUEST_DELAY_SECONDS)
            continue
        if d.get("square_feet"):
            r["square_feet"] = d["square_feet"]
            if r.get("price"):
                r["price_per_sqft"] = round(r["price"] / d["square_feet"], 2)
        if d.get("bathrooms"):
            r["bathrooms"] = float(d["bathrooms"])
        if d.get("available_date"):
            r["available_date"] = d["available_date"]
        if d.get("income_text"):
            req, found, restricted = detect_income_requirement(d["income_text"])
            r["income_requirement"], r["income_requirement_found"], r["income_restricted"] = (
                req, found, restricted)
        r["amenities"] = r.get("amenities") or []
        upsert_listing(r)
        updated += 1
        print(f"  [enrich] {r['city']}: sqft={d.get('square_feet')} ({updated})")
        time.sleep(REQUEST_DELAY_SECONDS)
    print(f"Enriched {updated} listings.")


def scrape(max_total: int = 400, **_) -> list:
    listings, seen = [], set()
    headers = {"User-Agent": USER_AGENT}
    for sub in SUBREGIONS:
        if len(listings) >= max_total:
            break
        url = f"{BASE}/search/{sub}/apa?bedrooms=3&availabilityMode=0"
        try:
            resp = requests.get(url, headers=headers, timeout=30)
            resp.raise_for_status()
            cards = _parse_results(resp.text, sub)
            added = 0
            for c in cards:
                if c["url"] in seen or not is_three_bed(c["title"], None):
                    continue
                seen.add(c["url"])
                listings.append(normalize(
                    source="craigslist",
                    source_id=c["url"],
                    url=c["url"],
                    address=c.get("location"),
                    city=c.get("location"),
                    bedrooms=3,
                    price=c.get("price"),
                    description=c["title"],
                    income_text=c["title"],
                    raw=c,
                ))
                added += 1
            print(f"  [craigslist] {sub}: +{added} (total {len(listings)})")
        except requests.RequestException as e:
            print(f"  [craigslist] {sub}: {e}")
        time.sleep(REQUEST_DELAY_SECONDS)
    return listings[:max_total]


if __name__ == "__main__":
    out = scrape()
    print(f"Craigslist returned {len(out)} listings")
