"""Build a portable HTML dashboard from the supplied retail records. No packages required."""
from decimal import Decimal
from pathlib import Path
from collections import Counter
from itertools import product
import csv
import json

from task1_cleaning import read_raw, clean_records

ROOT = Path(__file__).resolve().parent
SRC, INPUT, OUT = ROOT / "src", ROOT / "input", ROOT / "dist"
PAGE = OUT / "index.html"
RAW = INPUT / "retail-sales-raw.csv"
DIMS = ("month", "region", "category")


def read_table(path):
    with path.open(encoding="utf-8-sig", newline="") as fp:
        return list(csv.DictReader(fp))


def cents(amount):
    scaled = Decimal(amount) * 100
    if not scaled.is_finite() or scaled != int(scaled) or scaled < 0:
        raise ValueError("Amounts must be nonnegative and have at most two decimal places")
    return int(scaled)


def source_rows(path):
    raw = read_raw(path)
    clean, quarantine, log = clean_records(raw)
    counts = Counter(v["status"] for v in log)
    orders, ids = [], set()
    for item in clean:
        oid = item["order_id"]
        if not oid.strip() or oid in ids:
            raise ValueError("Expected one valid row per order ID")
        ids.add(oid)
        if not item["region"].strip() or not item["category"]:
            raise ValueError("Missing group label")
        qty, ret = int(item["quantity"]), int(item["returned"])
        price, cost = cents(item["unit_price"]), cents(item["unit_cost"])
        orders.append(dict(order=oid, date=item["date"], month=item["date"][:7],
                           region=item["region"], category=item["category"],
                           count=1, returns=ret, sales=qty * price * (1-ret),
                           cost=qty * cost * (1-ret)))
    if not orders:
        raise ValueError("No valid orders")
    if len(raw) != len(orders) + len(quarantine) + counts["duplicate"]:
        raise ValueError("Source count mismatch")
    return orders, dict(raw=len(raw), copies=counts["duplicate"], excluded=len(quarantine),
                        relabeled=sum(v["reason"] == "standardized category" for v in log))


def references():
    """Take an independent comparison from the detailed Task 2 CSV."""
    items = read_table(INPUT / "task2" / "by-month-region-category.csv")
    result = []
    for row in items:
        result.append(dict(month=row["month"], region=row["region"], category=row["category"],
                           count=int(row["valid_transactions"]), returns=int(row["returned_transactions"]),
                           sales=cents(row["net_sales"]), cost=cents(row["cost"])))
        if result[-1]["sales"] - result[-1]["cost"] != cents(row["gross_profit"]):
            raise ValueError("Inconsistent Task 2 profit")
    if not result or len(set(tuple(row[d] for d in DIMS) for row in result)) != len(result):
        raise ValueError("Task 2 comparison is empty or repeats a group")
    return result


def selections(orders):
    lists = [["All"] + sorted({o[field] for o in orders}) for field in DIMS]
    return product(*lists)


def compile_html():
    orders, info = source_rows(RAW)
    data = dict(orders=orders, reference=references(), source=info)
    page = (SRC / "layout.html").read_text(encoding="utf-8")
    for slot, filename in (("CSS", "styles.css"), ("LOGIC", "logic.js"), ("UI", "ui.js")):
        page = page.replace(f"<!--{slot}-->", (SRC / filename).read_text(encoding="utf-8"))
    payload = json.dumps(data, ensure_ascii=True, separators=(",", ":")).replace("<", r"\u003c")
    return page.replace("<!--DATA-->", payload), data


def main():
    text, data = compile_html()
    OUT.mkdir(exist_ok=True)
    PAGE.write_bytes(text.encode("utf-8"))
    orders, info = data["orders"], data["source"]
    print("Retail profitability | Task 3 | Synthetic records")
    print(f"{info['raw']} source rows = {len(orders)} valid + {info['copies']} copies + {info['excluded']} quarantined")
    print(f"Net sales     {sum(o['sales'] for o in orders)/100:>12,.2f} CU")
    print(f"Gross profit  {sum(o['sales']-o['cost'] for o in orders)/100:>12,.2f} CU")
    print("Open dist/index.html in your browser. Run python validate.py to verify the results.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, ArithmeticError, csv.Error) as exc:
        raise SystemExit(f"Build stopped. {exc}") from None
