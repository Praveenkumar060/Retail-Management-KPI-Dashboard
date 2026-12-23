"""Task 1. Clean the supplied synthetic retail transactions using standard Python."""

import csv
from datetime import date
from decimal import Decimal
from pathlib import Path

FIELDS = ["order_id", "date", "region", "category", "quantity", "unit_price",
          "unit_cost", "returned"]


def read_raw(path):
    """Keep the original text so that duplicate detection compares all eight fields."""
    if not path.is_file():
        raise ValueError("Missing input file")
    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        if not reader.fieldnames:
            raise ValueError("Empty input file")
        if reader.fieldnames != FIELDS:
            raise ValueError("Expected the eight original columns in their supplied order")
        rows = list(reader)
    if not rows:
        raise ValueError("No transaction rows")
    if any(None in row or None in row.values() for row in rows):
        raise ValueError("Every record must have eight fields")
    return rows


def save_csv(path, fields, rows):
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def valid_date(value):
    # Round-trip the calendar date so that only YYYY-MM-DD is accepted.
    try:
        return date.fromisoformat(value).isoformat() == value
    except ValueError:
        return False


def clean_records(rows):
    first_seen = {}
    accepted, quarantine, log = [], [], []
    # Row 1 is the header. These numbers match the original spreadsheet rows.
    for number, row in enumerate(rows, start=2):
        entry = dict(source_row=number, order_id=row["order_id"], status="",
                     reason="", duplicate_of_row="", raw_date=row["date"],
                     raw_unit_price=row["unit_price"], raw_category=row["category"],
                     clean_category="")
        log.append(entry)

        # 1. Compare original values before trimming or changing case.
        key = tuple(row[field] for field in FIELDS)
        if key in first_seen:
            entry.update(status="duplicate", reason="exact copy", duplicate_of_row=first_seen[key])
            continue
        first_seen[key] = number

        # 2. Keep all reasons on a single record, even if both checks fail.
        issues = []
        if not valid_date(row["date"]):
            issues.append("invalid date")
        if not row["unit_price"].strip():
            issues.append("missing unit_price")
        if issues:
            reason = " and ".join(issues)
            entry.update(status="quarantined", reason=reason)
            quarantine.append(dict(row, source_row=number, reason=reason))
            continue

        # 3. Guard the numeric assumptions used for this particular dataset.
        if row["returned"] not in ("0", "1"):
            raise ValueError(f"Unexpected return flag on row {number}")
        if not row["quantity"].isdecimal() or int(row["quantity"]) < 1:
            raise ValueError(f"Invalid quantity on row {number}")
        price = Decimal(row["unit_price"])
        if not price.is_finite() or price < 0 or price != price.quantize(Decimal("0.01")):
            raise ValueError(f"Invalid unit price on row {number}")

        # 4. Normalize the four single-word categories and exclude returns from sales.
        category = row["category"].strip().title()
        amount = Decimal("0") if row["returned"] == "1" else int(row["quantity"]) * price
        accepted.append(dict(row, category=category, sales_amount=f"{amount:.2f}"))
        entry.update(status="accepted", clean_category=category)
        if category != row["category"]:
            entry["reason"] = "standardized category"

    return accepted, quarantine, log


