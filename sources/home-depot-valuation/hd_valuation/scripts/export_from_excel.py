"""NOTE: needs the full local workbook; the public model/Home_Depot_DCF.xlsx has no raw prices.
Export the raw data in Home_Depot.xlsx into plain CSV files under data/.

Run once:  python scripts/export_from_excel.py path/to/Home_Depot.xlsx

PSEUDOCODE
    open the workbook (values only, not formulas)
    sheet "1a, 1b"  -> rows Revenue..Total Current Liabilities, columns 2021..2025
                    -> save as data/historical_financials.csv (one row per year)
    sheet "2"       -> columns Date, HD price, S&P 500 level, 1-month T-bill (% per year)
                    -> save as data/monthly_prices.csv
"""
import sys
from pathlib import Path

import openpyxl
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def main(xlsx_path: str) -> None:
    wb = openpyxl.load_workbook(xlsx_path, data_only=True)

    # --- historical financials (sheet "1a, 1b", rows 3-8, columns B-F) ---
    ws = wb["1a, 1b"]
    years = [ws.cell(2, c).value for c in range(2, 7)]
    names = {3: "revenue", 4: "ebit", 5: "d_and_a", 6: "capex",
             7: "current_assets", 8: "current_liabilities"}
    fin = {"year": years}
    for row, name in names.items():
        fin[name] = [ws.cell(row, c).value for c in range(2, 7)]
    fin = pd.DataFrame(fin)
    fin["capex"] = fin["capex"].abs()          # store capex as a positive outflow
    fin.to_csv(ROOT / "data" / "historical_financials.csv", index=False)

    # --- monthly prices (sheet "2", columns A-D) ---
    ws = wb["2"]
    rows = []
    for r in range(2, ws.max_row + 1):
        date, hd, spx, tbill = (ws.cell(r, c).value for c in range(1, 5))
        if date is None or hd is None:
            continue
        rows.append({"date": date.date(), "hd_price": hd, "sp500": spx,
                     "tbill_annual_pct": tbill})
    pd.DataFrame(rows).to_csv(ROOT / "data" / "monthly_prices.csv", index=False)
    print(f"Exported {len(fin)} years of financials and {len(rows)} months of prices.")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "Home_Depot.xlsx"))
