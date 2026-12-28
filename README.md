# Sihan Liang: personal website

Source of <https://sliang-bit.github.io>, a plain HTML, CSS and JavaScript site.

| Folder | What's inside |
| --- | --- |
| `index.html`, `assets/`, `projects/`, `portfolio/` | The website |
| `tools/update_portfolio.py` | Writes `portfolio/data.json`, the figures on the portfolio page, from Interactive Brokers data |
| [`sources/financial-statement-analysis/`](sources/financial-statement-analysis) | Report and Excel workbooks comparing Delta and American Airlines |
| [`sources/home-depot-valuation/`](sources/home-depot-valuation) | Report, Excel model and Python package valuing Home Depot |
| [`sources/household-energy-modeling/`](sources/household-energy-modeling) | Training scripts, experiment log and research poster |
| [`sources/stock-trading-game/`](sources/stock-trading-game) | Python stock trading game: version 2 and the 2024 original |

## Not included

- **Household energy data:** the scripts read `AZ_data_cleaned.xlsx`, prepared from the [NREL ResStock](https://resstock.nrel.gov/datasets) dataset.
- **Stock prices for the game:** for personal use only. The game's README describes the files it needs, and the browser version uses simulated prices.
- **Airline 10-K filings:** available from [SEC EDGAR](https://www.sec.gov/edgar/search/).
- **NodeBB team project:** the code belongs to the course's repository, so only the project page is here.
