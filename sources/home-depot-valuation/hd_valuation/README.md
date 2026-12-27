# Home Depot (NYSE: HD) — DCF Valuation in Python

A reproducible port of my Excel valuation of The Home Depot. It estimates CAPM beta from 60 months
of returns, builds a WACC from a credit-rating-based cost of debt, forecasts 10 years of free cash
flow to the firm, and stress-tests the result with sensitivity grids, scenarios and a reverse DCF.

**Base case: $227.33 per share vs. $339.01 market price (Nov 17, 2026, the day of HD's Q3 FY2026 results), 67.1% of price.**
The Python output matches the Excel model to the cent (see `tests/`).

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python scripts/fetch_public_data.py   # downloads prices (Yahoo Finance, FRED) to data/
python run_valuation.py          # prints the summary, writes outputs/ (fetches data if missing)
python -m pytest -q              # 11 checks, incl. "Python == Excel"
```

Change any input in `config/assumptions.yaml` and re-run, or point to your own file:
`python run_valuation.py --config my_case.yaml`.

## How it fits together

```
config/assumptions.yaml ─┐
data/monthly_prices.csv ─┼─> beta.py ──> wacc.py ──> dcf.py ──> analysis.py ──> outputs/
data/historical_*.csv  ──┘   (OLS)       (CAPM)     (FCFF)     (grids, scenarios, reverse DCF)
```

| File | What it does | Excel equivalent |
|---|---|---|
| `src/hd_valuation/beta.py` | OLS of HD excess returns on S&P 500 excess returns; SE, 95% CI, R², Blume adjustment | sheet `2` |
| `src/hd_valuation/wacc.py` | CAPM cost of equity, rating → Damodaran default spread (Jan 2026) → cost of debt, market-value weights | sheet `3` |
| `src/hd_valuation/dcf.py` | 10-year forecast, D&A fade, operating NWC, stub period to Nov 17 2026, terminal FCF = NOPAT × (1 − g/RONIC), TV `FCF₁₁ / (WACC − g)` | sheet `4` |
| `src/hd_valuation/analysis.py` | WACC × g grid, growth × margin grid, researched bear/base/bull, reverse DCF | sheet `5` |
| `src/hd_valuation/comps.py` | EV/EBITDA and P/E vs. Lowe's, implied HD price | sheet `6` |
| `scripts/fetch_public_data.py` | Downloads month-end HD adjusted close (Yahoo Finance), S&P 500 (FRED `SP500`) and 1-month T-bill (FRED `DGS1MO`) | sheet `2` |
| `scripts/export_from_excel.py` | Re-creates `data/*.csv` from the workbook | sheets `1a, 1b`, `2` |

Every module starts with a **PSEUDOCODE** block that explains the steps in plain language before the code.

## Key results

| | |
|---|---|
| Beta (60 monthly obs.) | 0.93 (95% CI 0.58–1.29), R² 0.32 |
| WACC | 8.58% (cost of equity 9.22%, ERP 4.41%, tax 24%) |
| Terminal value share of EV | 57.8% |
| Value per share | $227.33 (price $339.01) |
| Scenarios (bear / base / bull) | $192.20 / $227.33 / $278.96 |
| Probability-weighted (25/50/25) | $231.46 |
| At Lowe's multiples (EV/EBITDA, P/E) | $264.34, $270.93 |
| Reverse DCF | Market price needs margins ~5.2 pts higher every year, or ~5.5% perpetual growth |

![Valuation summary](outputs/football_field.png)
![FCF forecast](outputs/fcf_forecast.png)
![Sensitivity](outputs/sensitivity_heatmap.png)

## Key modelling choices

- **Operating working capital** excludes cash, short-term borrowings and current debt: $10,009M (6.08% of revenue) in FY2025.
- **D&A** fades from 2.50% to 2.13% of revenue as acquired-intangible amortization ($607M in FY2025) runs off, so capex exceeds D&A in the long run.
- **Terminal reinvestment** = g / RONIC = 2.5% / 25% = 10% of NOPAT.
- **Valuation date** Nov 17, 2026 (HD reported Q3 FY2026 that morning): 289 of 365 days of FY2026 have elapsed, so only the remaining 21% of FY2026 FCF is counted and discounting starts from that date.
- **Cost of debt** 5.10% (10-year Treasury, Nov 17) + 0.78% (Damodaran's January 2026 spread for an A2/A rating; HD's S&P rating is A). Interest coverage of 8.66x would give a synthetic AAA (0.40%) — Damodaran uses the actual rating when one exists.
- **Tax** 24% (FY2025 effective rate 23.9%); **ERP** 4.41% (Damodaran implied ERP at Nov 1, 2026, the latest published before the valuation date).

## Scenarios and comps

Scenarios (`assumptions.yaml → scenarios`) keep the base WACC and hold FY2026 at guidance:
- **Bear:** growth 0.8 pt below base from 2027 (back to the 2021–25 CAGR of ~2.2%), margin flat at the 12.4% FY2026 guidance, g = 2.0%.
- **Bull:** growth 1.0 pt above base (~4%, like FY2022/FY2024), margin recovers to 14.2% (FY2023 level) by 2035, g = 3.0%.

Comps (`assumptions.yaml → comps`) use Nov 17, 2026 prices and the latest guidance public on that date (Lowe's Q2 release of Aug 19, 2026, since its Q3 release came a day later); EV uses financial debt only (no leases).

## Data sources

| Input | Source |
|---|---|
| Financial statements FY2021–25, debt, cash, shares | Home Depot 10-K / 10-Q / 8-K earnings releases (SEC EDGAR) |
| HD prices (beta, Nov 17 close) | Yahoo Finance, adjusted close |
| S&P 500 index | FRED `SP500` (S&P Dow Jones Indices) |
| 1-month T-bill, 10-year Treasury | FRED `DGS1MO`, `DGS10` (Federal Reserve H.15) |
| ERP, rating → spread | Damodaran Online (NYU Stern) |
| Credit rating | S&P Global Ratings (A) |
| Lowe's | Lowe's Q2 FY2026 earnings release (SEC EDGAR) |

## Limitations / next steps

- Debt = financial debt at book value ($52,483M, Q3 FY2026) as a proxy for market value; lease liabilities are excluded because EBIT is after rent.
- Monthly prices are not committed: Yahoo Finance and S&P Dow Jones Indices data may be used for research but not redistributed, so `fetch_public_data.py` downloads them on your machine. Financial statements in `data/historical_financials.csv` come from HD's SEC filings (public).
- Comps use a single peer (Lowe's); adding Floor & Decor and other specialty retailers would make the benchmark more robust.
