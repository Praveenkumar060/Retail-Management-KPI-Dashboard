"""Verify Task 3 from a portable copy. Python 3.10+, standard library only."""
import csv
import hashlib
import json
import tempfile
from decimal import Decimal as D
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile
from build import DIMS, INPUT, PAGE, RAW, ROOT, compile_html, read_table, selections, source_rows
from task1_cleaning import FIELDS, save_csv

EVIDENCE = ROOT / "evidence"
ALL = ("All", "All", "All")
NORTH = ("All", "North", "All")
MANUAL = ("2026-03", "South", "Accessories")
EMPTY = ("2026-05", "West", "Office")
ZERO = ("2026-02", "East", "Accessories")


def require(check, reason):
    if not check:
        raise ValueError(reason)


def key(row):
    return tuple(row[k] for k in DIMS)


def group(rows, choice):
    return [r for r in rows if all(x == "All" or r[k] == x for k, x in zip(DIMS, choice))]


def baseline(choice, detail):
    """Sum independently saved Task 2 amounts in decimal units."""
    subset = group(detail, choice)
    valid = sum(int(r["valid_transactions"]) for r in subset)
    returns = sum(int(r["returned_transactions"]) for r in subset)
    sales = sum((D(r["net_sales"]) for r in subset), D("0"))
    profit = sum((D(r["gross_profit"]) for r in subset), D("0"))
    return dict(count=valid, returns=returns, sales=sales, profit=profit,
                margin=profit/sales if sales else None, rate=D(returns)/valid if valid else None)


def observed(row):
    return dict(count=row["count"], returns=row["returns"], sales=D(row["sales"])/100,
                profit=D(row["profit"])/100, margin=row["margin"], rate=row["rate"])


def rate_string(x):
    return "N/A" if x is None else f"{x:.10f}"


def audit_all():
    html, dataset = compile_html()
    require(html.encode("utf-8") == PAGE.read_bytes(), "The saved HTML differs from the source. Run python build.py.")
    js = json.loads((EVIDENCE/"observed.json").read_text(encoding="utf-8"), parse_float=D)
    require(js["sha256"] == hashlib.sha256(PAGE.read_bytes()).hexdigest(),
            "The saved JavaScript run belongs to another build. Run node check_filters.cjs.")
    actual = {key(r): observed(r) for r in js["rows"]}
    choices = list(selections(dataset["orders"]))
    require(set(choices) == set(actual) and len(choices) == len(js["rows"]), "Incomplete or repeated filter results")
    detail = read_table(INPUT/"task2"/"by-month-region-category.csv")
    checks = []
    for choice in choices:
        exp, obs = baseline(choice, detail), actual[choice]
        records = group(dataset["orders"], choice)
        # Independently aggregate the actual rows in the saved dashboard.
        gross = sum(r["sales"] for r in records)
        profit = gross - sum(r["cost"] for r in records)
        returned = sum(r["returns"] for r in records)
        require((len(records), returned, gross, profit) ==
                (obs["count"], obs["returns"], obs["sales"]*100, obs["profit"]*100),
                f"Saved observations differ from HTML rows for {choice}")
        require(rate_string(D(profit)/gross if gross else None) == rate_string(obs["margin"])
                and rate_string(D(returned)/len(records) if records else None) == rate_string(obs["rate"]),
                f"Rates disagree with HTML rows for {choice}")
        row = dict(zip(DIMS, choice))
        ok = True
        for k in ("count","returns","sales","profit","margin","rate"):
            def fmt(value):
                if k in ("margin","rate"):
                    return rate_string(value)
                return str(value) if k in ("count","returns") else f"{value:.2f}"
            row["task2_"+k], row["dashboard_"+k] = fmt(exp[k]), fmt(obs[k])
            ok = ok and fmt(exp[k]) == fmt(obs[k])
        row["status"] = "PASS" if ok else "FAIL"
        checks.append(row)
    save_csv(EVIDENCE/"reconciliation.csv", list(checks[0]), checks)
    require(all(r["status"] == "PASS" for r in checks), "A Task 2 difference was found in reconciliation.csv")
    # Also check each named Task 2 report so that no totals depend on one CSV alone.
    for filename in ("totals", "by-month", "by-region", "by-category", "by-month-category"):
        for r in read_table(INPUT/"task2"/(filename+".csv")):
            choice = tuple(r.get(k,"All") for k in DIMS)
            found = actual[choice]
            require((found["sales"], found["profit"], found["count"], found["returns"],
                     rate_string(found["margin"]), rate_string(found["rate"])) ==
                    (D(r["net_sales"]), D(r["gross_profit"]), int(r["valid_transactions"]),
                     int(r["returned_transactions"]), r["margin_pct"], r["return_rate"]),
                    f"Mismatch in {filename} for {choice}")
    return actual, checks, dataset


def missing_test():
    def check(path):
        try:
            source_rows(path)
        except ValueError as exc:
            return str(exc)
        return "Accepted bad file"
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "missing.csv"
        first = check(path)
        path.write_text("", encoding="utf-8")
        second = check(path)
        save_csv(path, FIELDS, [])
        return " | ".join((first, second, check(path)))


def violation_test():
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "invalid.csv"
        bad = dict(read_table(RAW)[0], returned="2")
        save_csv(path, FIELDS, [bad])
        try:
            source_rows(path)
        except ValueError as exc:
            return str(exc)
        return "Accepted invalid return flag"


def describe(t):
    margin = "N/A" if t["margin"] is None else f"{t['margin']:.2%}"
    rate = "N/A" if t["rate"] is None else f"{t['rate']:.2%}"
    return f"{t['count']} orders | {t['sales']:.2f} sales | {t['profit']:.2f} profit | {margin} margin | {rate} returns"


def manual_check(bundle):
    actual, _, data = bundle
    pair = group(data["orders"], MANUAL)
    require(sorted(r["order"] for r in pair) == ["ORD-0364", "ORD-0371"], "Manual order IDs differ")
    sales = 8*80 + 4*80
    cost = 8*D("41.58") + 4*D("43.69")
    require(sales == actual[MANUAL]["sales"] and sales-cost == actual[MANUAL]["profit"],
            "Two-order calculation disagrees with the dashboard")
    return describe(actual[MANUAL])


def check_workbook(checks):
    """Read cached values and check the formulas without changing the XLSX."""
    ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    path = EVIDENCE / "Dashboard_Validation.xlsx"
    with ZipFile(path) as book:
        strings = ["".join(v.text or "" for v in item.iter(ns+"t"))
                   for item in ET.fromstring(book.read("xl/sharedStrings.xml"))]
        def sheet(n):
            values = {}
            for c in ET.fromstring(book.read(f"xl/worksheets/sheet{n}.xml")).iter(ns+"c"):
                v = c.findtext(ns+"v")
                ref = c.get("r")
                require(c.get("t") != "e", f"Spreadsheet error in sheet {n} cell {ref}")
                if c.find(ns+"f") is not None:
                    require(v not in (None,""), f"No cached formula result in sheet {n} cell {ref}")
                if c.get("t") == "s":
                    v = strings[int(v)]
                if v:
                    values[ref] = v
            return values
        t, k, hand = sheet(1), sheet(2), sheet(3)
        for i, label, total in ((4,"All","699180"),(5,"North","177930")):
            require(t[f"A{i}"] == label and D(t[f"B{i}"]) == D(t[f"C{i}"]) == D(total)
                    and D(t[f"D{i}"]) == 0 and t[f"E{i}"] == "PASS", f"Template row {i} differs")
        for i,row in enumerate(checks,7):
            for col,field in zip("BCD",DIMS):
                require(k[f"{col}{i}"] == row[field], f"Wrong filter in Checks row {i}")
            for col,field in zip("EFGHIJKL",("task2_sales","dashboard_sales","task2_profit","dashboard_profit",
                                          "task2_margin","dashboard_margin","task2_rate","dashboard_rate")):
                exp, obs = row[field], k[f"{col}{i}"]
                require(obs == exp if exp == "N/A" else abs(D(obs)-D(exp)) < D("0.000000001"),
                        f"Checks {col}{i} differs")
            require(k[f"M{i}"] == "PASS", f"Checks row {i} failed")
        require(D(hand["F9"]) == 960 and abs(D(hand["H9"])-D("452.60")) < D("0.0001"), "Hand check failed")
    return "All and North match, 150 KPI rows agree, manual calculation matches"


def saved_ui(actual):
    # The browser interaction log is recorded evidence, not a live browser replay.
    samples = read_table(EVIDENCE/"browser-checks.csv")
    require(samples[-1]["action"] == "Reset filters" and key(samples[-1]) == ALL, "Reset evidence missing")
    for item in samples:
        t = actual[key(item)]
        found = [item[k] for k in ("net_sales_cu","gross_profit_cu","margin","return_rate")]
        target = [f"{t['sales']:.2f}", f"{t['profit']:.2f}",
                  "N/A" if t["margin"] is None else f"{t['margin']:.2%}", f"{t['rate']:.2%}"] if t["count"] else ["—"]*4
        require(target == found, f"Browser record differs for {item['action']}")
    return f"{len(samples)} browser observations agree, reset restores 483 orders"


def main():
    EVIDENCE.mkdir(exist_ok=True)
    template = read_table(INPUT / "validation-template.csv")
    cases = []
    log = ["Retail profitability | Task 3 | Synthetic data", "Amounts in currency units (CU).", ""]
    cache = []
    def bundle():
        if not cache:
            cache.append(audit_all())
        return cache[0]
    def check(name,expected,test,evidence):
        i = len(cases)
        case = template[i] if i < 3 else dict(test_id=f"T{i+1:02}",test_case=name)
        try:
            observed = test()
        except Exception as exc:
            observed = f"{type(exc).__name__} {exc}".replace(str(ROOT),".")
        status = "PASS" if observed == expected else "FAIL"
        case.update(expected=expected,observed=observed,pass_fail=status,evidence=evidence)
        cases.append(case)
        line = f"{case['test_id']} {status}  {case['test_case']}"
        print(line)
        log.extend([line,"Expected  "+expected,"Observed  "+observed,"Evidence  "+evidence,""])
    check("", "483 orders | 699180.00 sales | 244662.88 profit | 34.99% margin | 8.07% returns",
          lambda: describe(bundle()[0][ALL]),"input/task2/totals.csv and browser-checks.csv, initial load")
    check("", "Missing input file | Empty input file | No transaction rows",
          missing_test,"Temporary missing, empty and header-only files. See missing_test() in validate.py.")
    check("", "Unexpected return flag on row 2",violation_test,
          "Temporary copy with returned set to 2. Only 0 and 1 are valid. See violation_test().")
    check("North filter","126 orders | 177930.00 sales | 64348.53 profit | 36.17% margin | 8.73% returns",
          lambda: describe(bundle()[0][NORTH]),"Task 2 by-region.csv and North browser export")
    check("Manual subset","2 orders | 960.00 sales | 452.60 profit | 47.15% margin | 0.00% returns",
          lambda: manual_check(bundle()),"March / South / Accessories. ORD-0371 and ORD-0364. See the Manual tab.")
    check("Two returned orders","2 orders | 0.00 sales | 0.00 profit | N/A margin | 100.00% returns",
          lambda: describe(bundle()[0][ZERO]),"February / East / Accessories. ORD-0029 and ORD-0232.")
    check("No matching orders","0 orders | 0.00 sales | 0.00 profit | N/A margin | N/A returns",
          lambda: describe(bundle()[0][EMPTY]),"May / West / Office. Empty sums are zero. The UI hides the numbers and disables export.")
    check("Browser interactions and reset","9 browser observations agree, reset restores 483 orders",
          lambda: saved_ui(bundle()[0]),"browser-checks.csv records the actual UI run including the reset and no-data actions.")
    check("All filter comparisons","150 combinations matched Task 2",
          lambda: f"{len(bundle()[1])} combinations matched Task 2","reconciliation.csv and observed.json. Amounts reconciled to cents and rates to ten places.")
    check("Excel evidence","All and North match, 150 KPI rows agree, manual calculation matches",
          lambda: check_workbook(bundle()[1]),"Dashboard_Validation.xlsx, Template, Checks and Manual sheets")
    count = sum(r["pass_fail"]=="PASS" for r in cases)
    result = f"{count}/{len(cases)} tests passed"
    print(result)
    save_csv(EVIDENCE/"validation-results.csv",list(cases[0]),cases)
    (EVIDENCE/"test-log.txt").write_bytes(("\n".join(log+[result,""])).encode("utf-8"))
    if count != len(cases):
        raise SystemExit("Review evidence/test-log.txt.")


if __name__ == "__main__":
    main()
