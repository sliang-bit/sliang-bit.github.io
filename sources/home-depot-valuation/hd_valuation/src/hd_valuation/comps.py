"""Trading-comparables cross-check (EV/EBITDA and P/E).

PSEUDOCODE
    for each company:
        market cap        = price * shares
        enterprise value  = market cap + debt - cash
        EBITDA (FY2026E)  = sales * operating margin + D&A
        EV / EBITDA       = enterprise value / EBITDA
        P / E             = price / EPS
    peer multiple   = the peers' multiple (here: Lowe's)
    implied HD price (EV/EBITDA) = (peer EV/EBITDA * HD EBITDA - HD debt + HD cash) / HD shares
    implied HD price (P/E)       = peer P/E * HD EPS
"""
import pandas as pd


def comps_table(comps: dict) -> pd.DataFrame:
    rows = []
    for ticker, c in comps.items():
        mcap = c["price"] * c["shares"]
        ev = mcap + c["debt"] - c["cash"]
        ebit = c["sales_fy26e"] * c["op_margin_fy26e"]
        ebitda = ebit + c["d_and_a_fy26e"]
        rows.append({"ticker": ticker, "price": c["price"], "market_cap": mcap, "ev": ev,
                     "ebitda_fy26e": ebitda, "ebitda_margin": ebitda / c["sales_fy26e"],
                     "ev_ebitda": ev / ebitda, "pe": c["price"] / c["eps_fy26e"]})
    return pd.DataFrame(rows).set_index("ticker")


def implied_hd_prices(comps: dict, target: str = "HD") -> dict:
    t = comps_table(comps)
    peers = t.drop(index=target)
    hd, c = t.loc[target], comps[target]
    ev_mult, pe_mult = peers["ev_ebitda"].mean(), peers["pe"].mean()
    return {
        "peer_ev_ebitda": ev_mult,
        "peer_pe": pe_mult,
        "price_from_ev_ebitda": (ev_mult * hd["ebitda_fy26e"] - c["debt"] + c["cash"]) / c["shares"],
        "price_from_pe": pe_mult * c["eps_fy26e"],
    }
