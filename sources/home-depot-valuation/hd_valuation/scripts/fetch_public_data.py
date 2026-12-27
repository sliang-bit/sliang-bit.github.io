"""Download the market data used by the model from public sources.

    python scripts/fetch_public_data.py

Writes data/monthly_prices.csv (not committed to git: Yahoo Finance and S&P Dow Jones
Indices data may be viewed and used for research, but not redistributed).

PSEUDOCODE
    HD price      : Yahoo Finance chart API, daily adjusted close (dividends + splits)
    S&P 500 level : FRED series SP500 (S&P Dow Jones Indices), daily close
    1-month T-bill: FRED series DGS1MO (Federal Reserve H.15), daily, percent per year
    for each month Oct 2021 .. Oct 2026:
        keep the last available observation of the month for each series
    save date, hd_price, sp500, tbill_annual_pct
"""
import io
import json
import time
from pathlib import Path
from urllib.request import Request, urlopen

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
START, END = "2021-10-01", "2026-10-31"


def _get(url: str, ua: str = "python-urllib") -> bytes:
    with urlopen(Request(url, headers={"User-Agent": ua}), timeout=120) as r:
        return r.read()


def fred(series: str) -> pd.Series:
    url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series}&cosd=2021-09-01&coed=2026-12-31"
    df = pd.read_csv(io.BytesIO(_get(url)), parse_dates=["observation_date"], index_col=0, na_values=".")
    return df[series].dropna()


def yahoo_adjclose(ticker: str) -> pd.Series:
    p1 = int(time.mktime(time.strptime("2021-09-01", "%Y-%m-%d")))
    p2 = int(time.mktime(time.strptime("2026-12-31", "%Y-%m-%d")))
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}?period1={p1}&period2={p2}&interval=1d&events=div"
    j = json.loads(_get(url, ua="Mozilla/5.0"))["chart"]["result"][0]
    idx = pd.to_datetime(j["timestamp"], unit="s").normalize()
    return pd.Series(j["indicators"]["adjclose"][0]["adjclose"], index=idx).dropna()


def month_end(s: pd.Series) -> pd.Series:
    return s.groupby(s.index.to_period("M")).last()


def main() -> None:
    df = pd.DataFrame({
        "hd_price": month_end(yahoo_adjclose("HD")),
        "sp500": month_end(fred("SP500")),
        "tbill_annual_pct": month_end(fred("DGS1MO")),
    }).loc[START[:7]:END[:7]]
    df.index = df.index.to_timestamp(how="end").normalize()
    df.index.name = "date"
    (ROOT / "data").mkdir(exist_ok=True)
    df.to_csv(ROOT / "data" / "monthly_prices.csv")
    print(f"Wrote {len(df)} months to data/monthly_prices.csv")


if __name__ == "__main__":
    main()
