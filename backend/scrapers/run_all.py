"""Run every data source, store into SQLite, and report coverage.

Usage:
    python -m scrapers.run_all                 # all sources, headless
    python -m scrapers.run_all --sources rentcast zillow
    python -m scrapers.run_all --no-headless   # watch the browser (helps debugging)
    python -m scrapers.run_all --target 200
"""
import argparse
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))
from config import TARGET_LISTING_COUNT
from db import count_listings, init_db, upsert_many
from scrapers import apartments, craigslist, rentcast, trulia, zillow

# craigslist works with plain HTTP (no browser) and is the most reliable source.
SOURCES = {
    "craigslist": craigslist.scrape,
    "rentcast": rentcast.scrape,
    "zillow": zillow.scrape,
    "apartments": apartments.scrape,
    "trulia": trulia.scrape,
}


def run(sources, target, headless):
    init_db()
    grand_total = 0
    for name in sources:
        print(f"\n=== {name.upper()} ===")
        fn = SOURCES[name]
        try:
            if name == "rentcast":
                listings = fn(max_total=target)
            else:
                listings = fn(max_total=target, headless=headless)
        except TypeError:
            listings = fn()
        inserted = upsert_many(listings)
        grand_total += inserted
        print(f"  -> {len(listings)} scraped, {inserted} new rows stored")

    total = count_listings()
    print(f"\nDONE. {grand_total} new this run. {total} total listings in DB.")
    if total < TARGET_LISTING_COUNT:
        print(f"NOTE: below the {TARGET_LISTING_COUNT} target. Re-run from a "
              "residential IP, add the RentCast key, or add more sources/cities.")
    return total


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sources", nargs="+", default=list(SOURCES),
                    choices=list(SOURCES))
    ap.add_argument("--target", type=int, default=TARGET_LISTING_COUNT)
    ap.add_argument("--no-headless", dest="headless", action="store_false")
    ap.set_defaults(headless=True)
    args = ap.parse_args()
    run(args.sources, args.target, args.headless)


if __name__ == "__main__":
    main()
