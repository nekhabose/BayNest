"""Normalization helpers: turn raw per-platform records into a uniform listing dict."""
import re
from datetime import datetime, timezone

# Rough region buckets so the UI can group by area.
REGION_MAP = {
    "San Francisco": "SF", "Daly City": "SF", "Brisbane": "SF",
    "South San Francisco": "Peninsula", "San Bruno": "Peninsula",
    "Burlingame": "Peninsula", "San Mateo": "Peninsula", "Foster City": "Peninsula",
    "Redwood City": "Peninsula", "Menlo Park": "Peninsula", "Palo Alto": "Peninsula",
    "Mountain View": "South Bay", "Sunnyvale": "South Bay", "Santa Clara": "South Bay",
    "San Jose": "South Bay", "Cupertino": "South Bay", "Campbell": "South Bay",
    "Los Gatos": "South Bay", "Milpitas": "South Bay", "Morgan Hill": "South Bay",
    "Gilroy": "South Bay",
    "Oakland": "East Bay", "Berkeley": "East Bay", "Alameda": "East Bay",
    "Emeryville": "East Bay", "San Leandro": "East Bay", "Hayward": "East Bay",
    "Castro Valley": "East Bay", "Union City": "East Bay", "Newark": "East Bay",
    "Fremont": "East Bay", "Richmond": "East Bay",
    "Pleasanton": "Tri-Valley", "Dublin": "Tri-Valley", "Livermore": "Tri-Valley",
    "San Ramon": "Tri-Valley", "Danville": "Tri-Valley", "Walnut Creek": "Tri-Valley",
    "Concord": "East Bay", "Pleasant Hill": "East Bay", "Martinez": "East Bay",
    "Antioch": "East Bay", "Pittsburg": "East Bay", "Brentwood": "East Bay",
    "San Rafael": "North Bay", "Novato": "North Bay", "Petaluma": "North Bay",
    "Vallejo": "North Bay", "Fairfield": "North Bay",
}


def region_for(city: str | None) -> str | None:
    if not city:
        return None
    return REGION_MAP.get(city.strip().title())


def to_int(value):
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return int(value)
    digits = re.sub(r"[^\d]", "", str(value))
    return int(digits) if digits else None


def to_float(value):
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    m = re.search(r"[\d.]+", str(value))
    return float(m.group()) if m else None


def detect_income_requirement(text: str | None):
    """Look for income / affordability language. Returns (requirement, found, restricted)."""
    if not text:
        return None, 0, 0
    t = text.lower()
    restricted = bool(re.search(
        r"income[\s-]*(restricted|qualified|limited|capped)|affordable housing|"
        r"section\s*8|bmr\b|below market rate|ami\b|tax credit", t))
    m = re.search(r"(\d(?:\.\d)?)\s*x\s*(?:the\s*)?(?:monthly\s*)?rent", t)
    requirement = None
    if m:
        requirement = f"{m.group(1)}x rent"
    elif restricted:
        requirement = "income restricted"
    elif re.search(r"minimum income|income requirement|gross income|verify income", t):
        requirement = "income verification required"
    found = 1 if (requirement or restricted) else 0
    return requirement, found, 1 if restricted else 0


def normalize(*, source, source_id=None, url=None, address=None, city=None,
              state="CA", zip_code=None, latitude=None, longitude=None,
              bedrooms=None, bathrooms=None, price=None, square_feet=None,
              property_type=None, pet_policy=None, parking=None,
              available_date=None, amenities=None, description=None,
              listed_date=None, income_text=None, raw=None) -> dict:
    price_i = to_int(price)
    sqft_i = to_int(square_feet)
    ppsf = round(price_i / sqft_i, 2) if price_i and sqft_i else None

    income_req, income_found, restricted = detect_income_requirement(
        " ".join(filter(None, [income_text, description])))

    return {
        "source": source,
        "source_id": source_id or url or address,
        "url": url,
        "address": address,
        "city": (city or "").strip().title() or None,
        "state": state,
        "zip": zip_code,
        "region": region_for(city),
        "latitude": to_float(latitude),
        "longitude": to_float(longitude),
        "bedrooms": to_int(bedrooms),
        "bathrooms": to_float(bathrooms),
        "price": price_i,
        "square_feet": sqft_i,
        "price_per_sqft": ppsf,
        "property_type": property_type,
        "income_requirement": income_req,
        "income_requirement_found": income_found,
        "income_restricted": restricted,
        "pet_policy": pet_policy,
        "parking": parking,
        "available_date": available_date,
        "amenities": amenities or [],
        "description": description,
        "listed_date": listed_date,
        "scraped_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "raw_json": raw,
    }
