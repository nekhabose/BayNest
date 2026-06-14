"""Flask API serving rental listings to the React frontend."""
import sys
from pathlib import Path

from flask import Flask, jsonify, request, send_file
from flask_cors import CORS

sys.path.append(str(Path(__file__).resolve().parent))
from config import EXPORT_PATH
from db import init_db, query_listings, stats
from export_excel import build_workbook

app = Flask(__name__)
CORS(app)
init_db()


def _arg(name, cast=str, default=None):
    v = request.args.get(name)
    if v is None or v == "":
        return default
    try:
        return cast(v)
    except (ValueError, TypeError):
        return default


@app.get("/api/health")
def health():
    return jsonify(status="ok")


@app.get("/api/listings")
def listings():
    filters = {
        "city": _arg("city"),
        "source": _arg("source"),
        "min_price": _arg("min_price", int),
        "max_price": _arg("max_price", int),
        "min_sqft": _arg("min_sqft", int),
        "bedrooms": _arg("bedrooms", int),
        "search": _arg("search"),
        "sort": _arg("sort", str, "price"),
        "desc": _arg("desc", lambda x: x.lower() == "true", False),
        "limit": _arg("limit", int, 1000),
    }
    if _arg("income_restricted"):
        filters["income_restricted"] = _arg("income_restricted").lower() == "true"
    rows = query_listings(filters)
    return jsonify(count=len(rows), listings=rows)


@app.get("/api/stats")
def get_stats():
    return jsonify(stats())


@app.get("/api/export")
def export():
    path = build_workbook()
    return send_file(path, as_attachment=True,
                     download_name=Path(EXPORT_PATH).name)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001, debug=True)
