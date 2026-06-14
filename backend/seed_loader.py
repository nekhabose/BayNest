"""Load previously-fetched listing JSON into SQLite.

Used to seed the DB from real Craigslist data that was already pulled. Accepts
any number of files, each containing a JSON array of records shaped like:
    {"name","address","city","price","beds","sqft","url"}
Markdown ```json fences are tolerated. Records are filtered to genuine
3-bedroom units, normalized, deduped by URL, and upserted.

    python seed_loader.py file1.txt file2.json ...
    python seed_loader.py            # auto-globs data/seed/*.json
"""
import glob
import json
import re
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
from config import DATA_DIR
from db import count_listings, init_db, upsert_many
from models import normalize
from scrapers.craigslist import is_three_bed


def _load_json_array(path: str) -> list:
    text = Path(path).read_text(encoding="utf-8", errors="ignore")
    text = re.sub(r"^```(?:json)?\s*", "", text.strip())
    text = re.sub(r"\s*```$", "", text.strip())
    # Grab the outermost JSON array if there is surrounding prose.
    start, end = text.find("["), text.rfind("]")
    if start != -1 and end != -1:
        text = text[start:end + 1]
    try:
        return json.loads(text)
    except json.JSONDecodeError as e:
        print(f"  ! could not parse {path}: {e}")
        return []


def load_files(paths: list) -> int:
    seen, normalized = set(), []
    for path in paths:
        records = _load_json_array(path)
        kept = 0
        for rec in records:
            url = rec.get("url")
            title = rec.get("name") or rec.get("title") or ""
            if not url or url in seen:
                continue
            if not is_three_bed(title, rec.get("beds")):
                continue
            seen.add(url)
            price = rec.get("price")
            if not price or int(price) <= 0:   # 0 == price not retrieved
                price = None
            normalized.append(normalize(
                source="craigslist",
                source_id=url,
                url=url,
                address=rec.get("address") or rec.get("city"),
                city=rec.get("city"),
                bedrooms=3,
                price=price,
                square_feet=rec.get("sqft"),
                property_type="Apartment/House",
                description=title,
                income_text=title,
                raw=rec,
            ))
            kept += 1
        print(f"  {Path(path).name}: kept {kept} 3-bed of {len(records)}")
    inserted = upsert_many(normalized)
    return inserted


def main():
    init_db()
    paths = sys.argv[1:] or glob.glob(str(DATA_DIR / "seed" / "*.json"))
    if not paths:
        print("No input files given and data/seed/ is empty.")
        return
    inserted = load_files(paths)
    print(f"\nInserted {inserted} new listings. DB now has {count_listings()} total.")


if __name__ == "__main__":
    main()
