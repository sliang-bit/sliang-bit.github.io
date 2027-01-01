"""Update portfolio/data.json, the figures behind the portfolio page.

    python tools/update_portfolio.py input.json

input.json holds what Interactive Brokers reports, unchanged:
    as_of        time the data was read, with offset, e.g. "2026-12-28T18:10:00-05:00"
    performance  one period of the performance report: start_date, start_nav, cps, nav, dates
    positions    list of open positions
    cash         cash balance
    trades       list of trades, at least the last 30 days

The performance period only has to start on a day already in the history ("7D" is enough for
a daily run, "1M" after a gap). Its days replace the stored ones.

Account numbers, trade ids and order ids are never written to the output.
"""
import json
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

OUT = Path(__file__).resolve().parent.parent / "portfolio" / "data.json"
NEW_YORK = ZoneInfo("America/New_York")
TRADE_DAYS = 30

NAMES = {  # nicer than IBKR's capitals; anything missing is title-cased
    "AMZN": "Amazon.com",
    "BAC": "Bank of America",
    "GOOGL": "Alphabet (Class A)",
    "SNDK": "Sandisk",
}


def display_name(symbol, ibkr_name=""):
    return NAMES.get(symbol) or ibkr_name.title() or symbol


def one_year_before(day):
    try:
        return day.replace(year=day.year - 1)
    except ValueError:  # Feb 29
        return day.replace(year=day.year - 1, day=28)


def check_totals(positions, cash, perf):
    """Stop if the readings disagree, for example because one of them is stale or incomplete."""
    total = cash + sum(p["market_value"] for p in positions)
    nav = perf["nav"][-1]
    if abs(total - nav) > 0.03 * abs(nav):
        raise SystemExit(f"holdings and cash come to {total:.2f}, but performance reports {nav:.2f}")


def merge_history(history, perf, today):
    """History rows are [date, growth of $1, running profit in dollars].

    A day's profit is nav - nav / (1 + daily return). IBKR's daily return is measured on the
    opening value plus that day's deposits, so deposits never count as profit.
    """
    iso = lambda d: f"{d[:4]}-{d[4:6]}-{d[6:]}"
    start = iso(perf["start_date"])
    if not len(perf["cps"]) == len(perf["nav"]) == len(perf["dates"]):
        raise SystemExit("performance: cps, nav and dates differ in length")
    if not history:
        history = [[start, 1.0, 0.0]]
    kept = [row for row in history if row[0] <= start]
    if not kept or kept[-1][0] != start:
        raise SystemExit(f"performance starts on {start}, which is not in the history; use a longer period")

    _, growth, profit = kept[-1]
    previous = 0.0
    for day, cps, nav in zip(perf["dates"], perf["cps"], perf["nav"]):
        if iso(day) > today:  # the overnight session can already carry tomorrow's date
            break
        daily = (1 + cps) / (1 + previous) - 1
        previous = cps
        growth *= 1 + daily
        profit += nav - nav / (1 + daily)
        kept.append([iso(day), round(growth, 8), round(profit, 4)])

    # Keep one year, plus the day that the one-year change is measured from.
    cutoff = one_year_before(date.fromisoformat(kept[-1][0])).isoformat()
    first = max((i for i, row in enumerate(kept) if row[0] <= cutoff), default=0)
    return kept[first:]


def build_holdings(positions, cash):
    total = cash + sum(p["market_value"] for p in positions)
    rows = []
    for p in sorted(positions, key=lambda p: -p["market_value"]):
        cost = p["average_price"] * p["position"]
        rows.append({
            "symbol": p["contract_description"],
            "name": display_name(p["contract_description"]),
            "value": round(p["market_value"], 2),
            "weight": round(p["market_value"] / total, 4),
            "price": round(p["market_price"], 2),
            "average_cost": round(p["average_price"], 2),
            "profit": round(p["unrealized_pnl"], 2),
            "profit_pct": round(p["unrealized_pnl"] / abs(cost), 4),
        })
    return rows, {"value": round(cash, 2), "weight": round(cash / total, 4)}


def build_trades(trades, as_of):
    """Trades of the last 30 days, newest first. Partial fills of one order become one row."""
    first_day = as_of.date() - timedelta(days=TRADE_DAYS)
    orders = {}
    for t in trades:
        day = datetime.fromisoformat(t["trade_time"].replace("Z", "+00:00")).astimezone(NEW_YORK).date()
        if day < first_day:
            continue
        o = orders.setdefault((t["order_id"], day), {"fills": t, "day": day, "size": 0, "amount": 0, "fee": 0, "realized": 0})
        o["size"] += t["size"]
        o["amount"] += t["net_amount"]
        o["fee"] += t["commission"]
        o["realized"] += t["realized_pnl"]

    rows = []
    for o in sorted(orders.values(), key=lambda o: o["day"], reverse=True):
        t = o["fills"]
        row = {
            "date": o["day"].isoformat(),
            "side": t["side"],
            "symbol": t["symbol"],
            "name": display_name(t["symbol"], t["company_name"]),
            "price": round(o["amount"] / o["size"], 2),
            "amount": round(o["amount"], 2),
        }
        if t["side"] == "SELL":
            cost = o["amount"] - o["fee"] - o["realized"]
            row["profit"] = round(o["realized"], 2)
            row["profit_pct"] = round(o["realized"] / cost, 4)
        rows.append(row)
    return rows


def main():
    source = json.loads(Path(sys.argv[1]).read_text())
    stored = json.loads(OUT.read_text()) if OUT.exists() else {"history": []}
    as_of = datetime.fromisoformat(source["as_of"]).astimezone(NEW_YORK)
    check_totals(source["positions"], source["cash"], source["performance"])
    holdings, cash = build_holdings(source["positions"], source["cash"])
    data = {
        "as_of": as_of.isoformat(timespec="minutes"),
        "holdings": holdings,
        "cash": cash,
        "trades": build_trades(source["trades"], as_of),
        "history": merge_history(stored["history"], source["performance"], as_of.date().isoformat()),
    }
    text = json.dumps(data, indent=1)
    # One history row per line keeps the daily diffs short.
    rows = ",\n  ".join(json.dumps(row) for row in data["history"])
    text = text[: text.index('"history": [')] + '"history": [\n  ' + rows + "\n ]\n}\n"
    json.loads(text)
    OUT.write_text(text)
    print(f"{OUT.name}: {len(holdings)} holdings, {len(data['trades'])} trades, history {data['history'][0][0]} to {data['history'][-1][0]}")


if __name__ == "__main__":
    main()
