# Retail profitability | Management KPI dashboard

SWYNEX Data Analyst Internship · Task 3 · Synthetic retail data · 1 January to 30 May 2026

**Open the dashboard.** Extract the ZIP and double-click [dist/index.html](dist/index.html) in Chrome or Edge. Download the ZIP first if viewing this project in a repository. The dashboard runs offline.

![Four KPI cards, monthly trend, category margins and regional comparison](evidence/Retail_KPI_Dashboard.jpg)

## What management can see

The 483 valid orders generated **699,180.00 CU in net sales** and **244,662.88 CU in gross profit**. Gross margin was **34.99%** and the return rate was **8.07%**. CU means currency units because the file specifies no currency.

- **March led sales. May led profit.** From March to May, sales fell by 3,480.00 CU and costs fell by 5,209.00 CU. That left 1,729.00 CU more gross profit in May. The file ends on 30 May, so May may be incomplete.
- **Home led category margin** at 36.02%, 2.11 percentage points above Office. Switch from **Margin** to **Profit** to compare amounts.
- **West led sales** at 195,320.00 CU. North had the best margin at 36.17%. South had the highest return rate, 11 of 113 orders (9.73%). Compare South by category to investigate. The records do not explain why customers returned items.

## Demonstrate the filters

Choose **North** and open **Check totals**. All differences from Task 2 should be zero. Close the comparison and add **March 2026**. Use **Export CSV** to save the selected totals and breakdowns. Each breakdown covers the same orders, so adding them together would double-count orders.

| Month | Region | Category | Expected result |
| --- | --- | --- | --- |
| All | North | All | 126 orders, 177,930.00 CU sales and 36.17% margin |
| March | North | All | 57,480.00 CU sales and 18,981.36 CU profit |
| March | South | Accessories | Two orders, 960.00 CU sales and 452.60 CU profit |
| February | East | Accessories | Two returns, zero sales and profit, N/A margin and 100% return rate |
| May | West | Office | No orders, dashes on cards and export disabled |

Use **Reset filters** or **Show all orders** to restore all 483 orders. The header shows the first and last matching dates. Months with no records have no plotted point.

## Data and decisions

1. [The cleaning script](task1_cleaning.py) compares all eight [original fields](input/data-dictionary.csv) in the [supplied CSV](input/retail-sales-raw.csv). Of 525 rows, it removes 25 extra copies and excludes 17 other rows. Ten have invalid dates, eight lack a price and one has both issues. It standardizes eight category labels.
2. [The build script](build.py) checks for unique valid order IDs, positive whole quantities, nonnegative prices and costs in hundredths, and return flags of 0 or 1. It embeds the accepted orders and [dashboard code](src/) in one HTML file.
3. Net sales and cost sum quantity times unit price or unit cost across 444 non-returned orders. Gross profit equals sales less cost (454,517.12 CU). Margin divides total profit by total sales. The 39 returns count only toward the return rate, calculated as returns divided by all valid orders. Rates with zero denominators show N/A.
4. The dashboard compares each selection with the [Task 2 reports](input/task2/) from the same synthetic source. Only the cleaned orders drive the charts.

## Reproduce the checks in VS Code

Open the extracted **Retail_Task3** folder. Choose **Terminal → New Terminal** and run these PowerShell commands with Python 3.10 or newer. No Python packages are required.

```powershell
python build.py
python validate.py
Start-Process .\dist\index.html
```

**10 of 10 tests passed.** The [test log](evidence/test-log.txt) and [completed template](evidence/validation-results.csv) include normal, missing, empty, header-only and invalid input checks. The invalid case changes a return flag to 2 in a temporary copy.

- [Workbook](evidence/Dashboard_Validation.xlsx) includes **Template** for sales, **Checks** for four KPIs and **Manual** for two March orders. ORD-0371 and ORD-0364 give 12 × 80.00 = 960.00 in sales and (8 × 41.58) + (4 × 43.69) = 507.40 in cost.
- [Reconciliation](evidence/reconciliation.csv) covers 150 selections including All (6 month choices × 5 region choices × 5 category choices). Amounts match to hundredths of a CU and rates to ten decimal places as fractions.
- Python recomputes totals and checks the [saved JavaScript results](evidence/observed.json) against this exact build. To regenerate them, run `node check_filters.cjs` with Node.js 18+ between the two Python commands. The workbook and [browser observations](evidence/browser-checks.csv) are saved evidence. Repeat the demonstration to retest the controls. New data requires fresh comparisons and evidence.
