"""RentCast API client -- the reliable, legal backbone for listing data.

Get a free API key at https://www.rentcast.io/api and export it:
    export RENTCAST_API_KEY="..."
Free tier allows ~50 requests/month; paid plans scale cheaply. Each request
below pulls up to `limit` active rental listings for one city.
"""
import sys
import time
from pathlib import Path

import requests

sys.path.append(str(Path(__file__).resolve().parent.parent))
from config import (BAY_AREA_CITIES, RENTCAST_API_KEY, RENTCAST_BASE_URL,
                    REQUEST_DELAY_SECONDS, TARGET_BEDROOMS)
from models import normalize


def _fetch_city(city: str, state: str, limit: int = 50) -> list:
    """Pull active 3-bed rental listings for a single city."""
    url = f"{RENTCAST_BASE_URL}/listings/rental/long-term"
    params = {
        "city": city,
        "state": state,
        "bedrooms": TARGET_BEDROOMS,
        "status": "Active",
        "limit": limit,
    }
    headers = {"X-Api-Key": RENTCAST_API_KEY, "Accept": "application/json"}
    resp = requests.get(url, params=params, headers=headers, timeout=30)
    resp.raise_for_status()
    data = resp.json()
    records = data if isinstance(data, list) else data.get("listings", data.get("data", []))
    return records or []


def _normalize_record(rec: dict) -> dict:
    return normalize(
        source="rentcast",
        source_id=str(rec.get("id") or rec.get("listingId") or rec.get("formattedAddress")),
        url=rec.get("listingUrl") or rec.get("url"),
        address=rec.get("formattedAddress") or rec.get("addressLine1"),
        city=rec.get("city"),
        state=rec.get("state", "CA"),
        zip_code=rec.get("zipCode"),
        latitude=rec.get("latitude"),
        longitude=rec.get("longitude"),
        bedrooms=rec.get("bedrooms"),
        bathrooms=rec.get("bathrooms"),
        price=rec.get("price"),
        square_feet=rec.get("squareFootage"),
        property_type=rec.get("propertyType"),
        listed_date=rec.get("listedDate"),
        description=rec.get("description"),
        raw=rec,
    )


def scrape(limit_per_city: int = 50, max_total: int = 200) -> list:
    if not RENTCAST_API_KEY:
        print("  [rentcast] RENTCAST_API_KEY not set -- skipping. "
              "Get one free at https://www.rentcast.io/api")
        return []

    listings = []
    for city, state in BAY_AREA_CITIES:
        if len(listings) >= max_total:
            break
        try:
            records = _fetch_city(city, state, limit=limit_per_city)
            normd = [_normalize_record(r) for r in records]
            listings.extend(normd)
            print(f"  [rentcast] {city}: {len(normd)} listings (total {len(listings)})")
        except requests.HTTPError as e:
            print(f"  [rentcast] {city}: HTTP {e.response.status_code} -- {e}")
            if e.response.status_code in (401, 403):
                print("  [rentcast] auth/quota problem -- stopping.")
                break
        except requests.RequestException as e:
            print(f"  [rentcast] {city}: {e}")
        time.sleep(REQUEST_DELAY_SECONDS)
    return listings[:max_total]


if __name__ == "__main__":
    out = scrape()
    print(f"RentCast returned {len(out)} listings")
