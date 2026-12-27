# The Home Depot (NYSE: HD) — DCF Equity Valuation

A full equity valuation of The Home Depot as of **November 17, 2026** (the day HD reported Q3 FY2026),
built three ways that agree to the cent: a written report, an Excel model and a tested Python package.

**Result: $227.33 per share vs. a $339.01 market price (67.1% of price) → Sell.**
Bear / base / bull $192.20 / $227.33 / $278.96 (probability-weighted $231.46); Lowe's multiples imply $264–$271.

Project page: https://sliang-bit.github.io/projects/home-depot-valuation/

| Folder | What's inside |
|---|---|
| [`report/`](report/) | Equity research report (PDF): investment summary, cost of capital, DCF, scenarios, comps, sourced exhibits, references |
| [`model/`](model/) | Excel model (`Home_Depot_DCF.xlsx`): inputs, beta regression, WACC, 10-year DCF, scenarios, Lowe's comps |
| [`hd_valuation/`](hd_valuation/) | Python port: OLS beta with inference, WACC, FCFF DCF with stub period, sensitivity grids, scenarios, reverse DCF, comps, charts, 11 tests (incl. "Python == Excel") |

## Run it

```bash
cd hd_valuation
pip install -r requirements.txt
python scripts/fetch_public_data.py   # downloads month-end prices from Yahoo Finance and FRED
python run_valuation.py               # prints the valuation, writes outputs/
python -m pytest -q
```

## Method in one paragraph

CAPM beta from 60 monthly excess returns (β = 0.93, 95% CI 0.58–1.29). Cost of debt = 10-year Treasury
(5.10%) + Damodaran's default spread for HD's A rating (0.78%); ERP = Damodaran implied ERP (4.41%, Nov 1, 2026);
WACC 8.58%. Ten-year FCFF forecast (revenue growth 4.5% → 2.5%, operating margin 12.5% → 13.2%, D&A fade,
operating working capital, stub period), terminal value with reinvestment = g / RONIC. Terminal value is 57.8% of EV.
A reverse DCF shows the price needs margins ~5.2 points higher every year, or 5.5% perpetual growth.

## Data sources and licensing

All inputs come from public sources: Home Depot and Lowe's SEC filings (EDGAR), FRED (10-year and 1-month
Treasury yields, S&P 500), Yahoo Finance (share prices), Damodaran Online (ERP, rating spreads) and
S&P Global Ratings (credit rating). Raw price and index series are **not** committed because Yahoo Finance and
S&P Dow Jones Indices do not allow redistribution; the fetch script downloads them. The Excel model in this repo
keeps monthly returns but not the price levels. See the report's References for every figure.

*Academic project; not investment advice.*
