"""Central configuration for the Bay Area rental search system."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

DB_PATH = os.environ.get("RENT_DB_PATH", str(DATA_DIR / "rentals.db"))
EXPORT_PATH = str(DATA_DIR / "bay_area_3bed_rentals.xlsx")

# RentCast API (https://www.rentcast.io/api) -- set this in your environment.
#   export RENTCAST_API_KEY="your_key_here"
RENTCAST_API_KEY = os.environ.get("RENTCAST_API_KEY", "")
RENTCAST_BASE_URL = "https://api.rentcast.io/v1"

# What we are searching for.
TARGET_BEDROOMS = 3
TARGET_LISTING_COUNT = 200

# Bay Area + ~1hr commute radius (through Livermore and the outer East Bay /
# North Bay / South Bay). (city, state) tuples used for per-market queries.
BAY_AREA_CITIES = [
    ("San Francisco", "CA"), ("Oakland", "CA"), ("Berkeley", "CA"),
    ("San Jose", "CA"), ("Fremont", "CA"), ("Hayward", "CA"),
    ("San Mateo", "CA"), ("Redwood City", "CA"), ("Palo Alto", "CA"),
    ("Mountain View", "CA"), ("Sunnyvale", "CA"), ("Santa Clara", "CA"),
    ("Daly City", "CA"), ("San Leandro", "CA"), ("Union City", "CA"),
    ("Newark", "CA"), ("Milpitas", "CA"), ("Pleasanton", "CA"),
    ("Dublin", "CA"), ("Livermore", "CA"), ("Walnut Creek", "CA"),
    ("Concord", "CA"), ("Richmond", "CA"), ("San Rafael", "CA"),
    ("Vallejo", "CA"), ("Fairfield", "CA"), ("Antioch", "CA"),
    ("Pittsburg", "CA"), ("Brentwood", "CA"), ("Castro Valley", "CA"),
    ("Alameda", "CA"), ("Emeryville", "CA"), ("Foster City", "CA"),
    ("Burlingame", "CA"), ("San Bruno", "CA"), ("South San Francisco", "CA"),
    ("Cupertino", "CA"), ("Campbell", "CA"), ("Los Gatos", "CA"),
    ("Morgan Hill", "CA"), ("Gilroy", "CA"), ("Novato", "CA"),
    ("Petaluma", "CA"), ("San Ramon", "CA"), ("Danville", "CA"),
    ("Martinez", "CA"), ("Brisbane", "CA"), ("Menlo Park", "CA"),
    ("Cupertino", "CA"), ("Pleasant Hill", "CA"),
]

# Polite scraping defaults.
REQUEST_DELAY_SECONDS = 3.0
USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)
