# Sihan Liang: personal website

Source of <https://sliang-bit.github.io>, a plain HTML, CSS and JavaScript site.

| Folder | What's inside |
| --- | --- |
| `index.html`, `assets/`, `projects/`, `skills/`, `portfolio/` | The website |
| `assets/lang.js`, `words.js` files | Chinese and Spanish translations, and the code that swaps them in |
| `tools/check_translations.py` | Lists text that has no translation yet |
| `tools/update_portfolio.py` | Writes `portfolio/data.json`, the figures on the portfolio page, from Interactive Brokers data |
| [`sources/financial-statement-analysis/`](sources/financial-statement-analysis) | Report and Excel workbooks comparing Delta and American Airlines |
| [`sources/home-depot-valuation/`](sources/home-depot-valuation) | Report, Excel model and Python package valuing Home Depot |
| [`sources/household-energy-modeling/`](sources/household-energy-modeling) | Training scripts, experiment log and research poster |
| [`sources/stock-trading-game/`](sources/stock-trading-game) | Python stock trading game: version 2 and the 2024 original |

## Languages

Pages are written in English. Add `?lang=zh` or `?lang=es` to any address to open it in Chinese or Spanish.
After changing words on a page, update the matching entry in the `words.js` beside it (words shared by several
pages are in `assets/lang.js`), raise the `?v=` number on that file, and run `python tools/check_translations.py`.

## Not included

- **Household energy data:** the scripts read `AZ_data_cleaned.xlsx`, prepared from the [NREL ResStock](https://resstock.nrel.gov/datasets) dataset.
- **Stock prices for the game:** for personal use only. The game's README describes the files it needs, and the browser version uses simulated prices.
- **Airline 10-K filings:** available from [SEC EDGAR](https://www.sec.gov/edgar/search/).
- **NodeBB team project:** the code belongs to the course's repository, so only the project page is here.
- **Memory allocator:** Carnegie Mellon does not allow solutions to this assignment to be posted, so only the project page is here.
- **Trading strategies and backtesting system:** in progress. The project page shows portfolio totals only, because the price data (Tiingo) is licensed for personal use.
