"""SQLite storage layer for rental listings."""
import json
import sqlite3
from contextlib import contextmanager

from config import DB_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS listings (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    source            TEXT    NOT NULL,           -- rentcast | zillow | apartments | trulia | manual
    source_id         TEXT,                       -- platform's own id when available
    url               TEXT,
    address           TEXT,
    city              TEXT,
    state             TEXT,
    zip               TEXT,
    region            TEXT,                        -- East Bay / South Bay / North Bay / Tri-Valley / SF
    latitude          REAL,
    longitude         REAL,
    bedrooms          INTEGER,
    bathrooms         REAL,
    price             INTEGER,                     -- monthly rent in USD
    square_feet       INTEGER,
    price_per_sqft    REAL,
    property_type     TEXT,
    income_requirement        TEXT,                -- e.g. "3x rent", "income restricted", or NULL
    income_requirement_found  INTEGER DEFAULT 0,   -- 1 if income info was retrieved, else 0
    income_restricted INTEGER DEFAULT 0,           -- 1 if affordable / income-capped unit
    pet_policy        TEXT,
    parking           TEXT,
    available_date    TEXT,
    amenities         TEXT,                        -- JSON array
    description       TEXT,
    listed_date       TEXT,
    scraped_at        TEXT,
    raw_json          TEXT,
    UNIQUE(source, source_id)
);

CREATE INDEX IF NOT EXISTS idx_listings_city  ON listings(city);
CREATE INDEX IF NOT EXISTS idx_listings_price ON listings(price);
CREATE INDEX IF NOT EXISTS idx_listings_beds  ON listings(bedrooms);
"""

# Columns that map 1:1 to a normalized listing dict.
COLUMNS = [
    "source", "source_id", "url", "address", "city", "state", "zip", "region",
    "latitude", "longitude", "bedrooms", "bathrooms", "price", "square_feet",
    "price_per_sqft", "property_type", "income_requirement",
    "income_requirement_found", "income_restricted", "pet_policy", "parking",
    "available_date", "amenities", "description", "listed_date", "scraped_at",
    "raw_json",
]


@contextmanager
def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with get_conn() as conn:
        conn.executescript(SCHEMA)


def upsert_listing(listing: dict) -> bool:
    """Insert or update one normalized listing. Returns True if newly inserted."""
    row = {k: listing.get(k) for k in COLUMNS}
    if isinstance(row.get("amenities"), (list, dict)):
        row["amenities"] = json.dumps(row["amenities"])
    if isinstance(row.get("raw_json"), (list, dict)):
        row["raw_json"] = json.dumps(row["raw_json"])

    placeholders = ", ".join(["?"] * len(COLUMNS))
    update_clause = ", ".join(f"{c}=excluded.{c}" for c in COLUMNS
                              if c not in ("source", "source_id"))
    sql = f"""
        INSERT INTO listings ({", ".join(COLUMNS)})
        VALUES ({placeholders})
        ON CONFLICT(source, source_id) DO UPDATE SET {update_clause}
    """
    with get_conn() as conn:
        cur = conn.execute(sql, [row[c] for c in COLUMNS])
        return cur.rowcount == 1


def upsert_many(listings: list) -> int:
    inserted = 0
    for l in listings:
        try:
            if upsert_listing(l):
                inserted += 1
        except sqlite3.IntegrityError:
            continue
    return inserted


def count_listings(where: str = "", params=()) -> int:
    with get_conn() as conn:
        q = "SELECT COUNT(*) AS n FROM listings"
        if where:
            q += f" WHERE {where}"
        return conn.execute(q, params).fetchone()["n"]


def query_listings(filters: dict | None = None) -> list:
    """Flexible filtered query used by the API."""
    filters = filters or {}
    clauses, params = [], []

    if filters.get("city"):
        clauses.append("LOWER(city) = LOWER(?)")
        params.append(filters["city"])
    if filters.get("source"):
        clauses.append("source = ?")
        params.append(filters["source"])
    if filters.get("min_price") is not None:
        clauses.append("price >= ?")
        params.append(filters["min_price"])
    if filters.get("max_price") is not None:
        clauses.append("price <= ?")
        params.append(filters["max_price"])
    if filters.get("min_sqft") is not None:
        clauses.append("square_feet >= ?")
        params.append(filters["min_sqft"])
    if filters.get("bedrooms") is not None:
        clauses.append("bedrooms = ?")
        params.append(filters["bedrooms"])
    if filters.get("income_restricted") is not None:
        clauses.append("income_restricted = ?")
        params.append(1 if filters["income_restricted"] else 0)
    if filters.get("search"):
        clauses.append("(address LIKE ? OR description LIKE ? OR city LIKE ?)")
        term = f"%{filters['search']}%"
        params += [term, term, term]

    where = " AND ".join(clauses)
    sort = filters.get("sort", "price")
    if sort not in {"price", "square_feet", "price_per_sqft", "bedrooms",
                    "region", "city", "scraped_at"}:
        sort = "price"
    direction = "DESC" if filters.get("desc") else "ASC"

    sql = "SELECT * FROM listings"
    if where:
        sql += f" WHERE {where}"
    sql += f" ORDER BY {sort} IS NULL, {sort} {direction}"
    if filters.get("limit"):
        sql += " LIMIT ?"
        params.append(int(filters["limit"]))

    with get_conn() as conn:
        rows = [dict(r) for r in conn.execute(sql, params).fetchall()]
    for r in rows:
        if r.get("amenities"):
            try:
                r["amenities"] = json.loads(r["amenities"])
            except (ValueError, TypeError):
                r["amenities"] = []
    return rows


def stats() -> dict:
    with get_conn() as conn:
        total = conn.execute("SELECT COUNT(*) n FROM listings").fetchone()["n"]
        by_source = {r["source"]: r["n"] for r in conn.execute(
            "SELECT source, COUNT(*) n FROM listings GROUP BY source")}
        by_city = {r["city"]: r["n"] for r in conn.execute(
            "SELECT city, COUNT(*) n FROM listings GROUP BY city ORDER BY n DESC LIMIT 25")}
        agg = conn.execute(
            "SELECT AVG(price) avg_price, MIN(price) min_price, MAX(price) max_price, "
            "AVG(square_feet) avg_sqft FROM listings WHERE price > 0").fetchone()
    return {
        "total": total,
        "by_source": by_source,
        "by_city": by_city,
        "avg_price": round(agg["avg_price"] or 0),
        "min_price": agg["min_price"] or 0,
        "max_price": agg["max_price"] or 0,
        "avg_sqft": round(agg["avg_sqft"] or 0),
    }


if __name__ == "__main__":
    init_db()
    print(f"Initialized DB at {DB_PATH}")
