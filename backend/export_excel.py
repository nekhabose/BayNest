"""Export the SQLite listings into a polished, filterable Excel workbook."""
import sys
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo

sys.path.append(str(Path(__file__).resolve().parent))
from config import EXPORT_PATH
from db import query_listings, stats

COLUMNS = [
    ("source", "Source", 12),
    ("city", "City", 16),
    ("region", "Region", 12),
    ("address", "Address", 34),
    ("zip", "ZIP", 8),
    ("bedrooms", "Beds", 6),
    ("bathrooms", "Baths", 7),
    ("price", "Rent ($/mo)", 12),
    ("square_feet", "Sq Ft", 9),
    ("price_per_sqft", "$/sqft", 9),
    ("property_type", "Type", 14),
    ("income_requirement", "Income Req.", 18),
    ("income_requirement_found", "Income Info?", 12),
    ("income_restricted", "Income Restricted?", 16),
    ("pet_policy", "Pets", 14),
    ("parking", "Parking", 14),
    ("available_date", "Available", 12),
    ("latitude", "Lat", 11),
    ("longitude", "Lng", 11),
    ("url", "Listing URL", 50),
    ("scraped_at", "Scraped At", 22),
]

HEADER_FILL = PatternFill("solid", fgColor="1F4E78")
HEADER_FONT = Font(color="FFFFFF", bold=True, size=11)
TITLE_FONT = Font(bold=True, size=16, color="1F4E78")


def _yesno(v):
    return "Yes" if v else "No"


def build_workbook(path: str = EXPORT_PATH) -> str:
    rows = query_listings({"limit": 100000})
    s = stats()

    wb = Workbook()

    # ----- Summary sheet -----
    summ = wb.active
    summ.title = "Summary"
    summ["A1"] = "Bay Area 3-Bedroom Rentals"
    summ["A1"].font = TITLE_FONT
    summary_rows = [
        ("Total listings", s["total"]),
        ("Average rent", f"${s['avg_price']:,}/mo"),
        ("Rent range", f"${s['min_price']:,} - ${s['max_price']:,}"),
        ("Average sq ft", f"{s['avg_sqft']:,}"),
        ("", ""),
        ("Listings by source", ""),
    ]
    for src, n in s["by_source"].items():
        summary_rows.append((f"   {src}", n))
    summary_rows.append(("", ""))
    summary_rows.append(("Top cities", ""))
    for city, n in list(s["by_city"].items())[:15]:
        summary_rows.append((f"   {city}", n))

    for i, (k, v) in enumerate(summary_rows, start=3):
        summ[f"A{i}"] = k
        summ[f"B{i}"] = v
        if k and not k.startswith("   "):
            summ[f"A{i}"].font = Font(bold=True)
    summ.column_dimensions["A"].width = 26
    summ.column_dimensions["B"].width = 26

    # ----- Listings sheet -----
    ws = wb.create_sheet("Listings")
    for c, (_, header, width) in enumerate(COLUMNS, start=1):
        cell = ws.cell(row=1, column=c, value=header)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center")
        ws.column_dimensions[get_column_letter(c)].width = width

    for r, listing in enumerate(rows, start=2):
        for c, (key, _, _) in enumerate(COLUMNS, start=1):
            v = listing.get(key)
            if key in ("income_requirement_found", "income_restricted"):
                v = _yesno(v)
            cell = ws.cell(row=r, column=c, value=v)
            if key == "price" and isinstance(v, (int, float)):
                cell.number_format = '$#,##0'
            elif key in ("price_per_sqft",) and isinstance(v, (int, float)):
                cell.number_format = '$#,##0.00'
            elif key == "square_feet" and isinstance(v, (int, float)):
                cell.number_format = '#,##0'

    ws.freeze_panes = "A2"
    last_col = get_column_letter(len(COLUMNS))
    last_row = max(2, len(rows) + 1)
    table = Table(displayName="Listings",
                  ref=f"A1:{last_col}{last_row}")
    table.tableStyleInfo = TableStyleInfo(
        name="TableStyleMedium2", showRowStripes=True, showColumnStripes=False)
    ws.add_table(table)

    wb.save(path)
    return path


if __name__ == "__main__":
    out = build_workbook()
    print(f"Wrote {out}")
