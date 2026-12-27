"""Free-cash-flow-to-the-firm DCF (sheet "4" in the Excel model).

PSEUDOCODE
    for each year t = 1..11 (11 = terminal year):
        revenue_t  = revenue_{t-1} * (1 + growth_t)
        EBIT_t     = revenue_t * margin_t
        NOPAT_t    = EBIT_t * (1 - tax)
        D&A%_t     = straight line from D&A%_start (year 1) to D&A%_end (year 10), year 11 = end
                     (acquired-intangible amortization runs off, leaving depreciation only)
        D&A_t      = revenue_t * D&A%_t
        capex_t    = capex_{t-1} * (1 + growth_t)
        NWC_t      = revenue_t * operating-NWC%        (operating = excludes cash and short-term debt)
        dNWC_t     = NWC_t - NWC_{t-1}
        FCF_t      = NOPAT_t + D&A_t - capex_t - dNWC_t

    terminal-year FCF is re-based on growth economics:
        reinvestment rate = g / RONIC              (to grow at g you must reinvest g/RONIC of NOPAT)
        FCF_11            = NOPAT_11 * (1 - g / RONIC)

    stub period (valuation date inside FY2026):
        e                 = fraction of FY2026 already elapsed (288/365)
        year-1 cash flow  = FCF_1 * (1 - e)        (the elapsed part is already in today's cash/debt)
        discount factor_t = (1 + WACC)^(t - e)     (minus another 0.5 with mid-year convention)

    PV of forecast    = sum over t = 1..10 of cash flow_t / discount factor_t
    terminal value    = FCF_11 / (WACC - g)    (value at end of year 10)
    PV of TV          = terminal value / discount factor_10
    enterprise value  = PV of forecast + PV of TV
    equity value      = enterprise value - debt + cash
    value per share   = equity value / shares outstanding
"""
from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass
class DcfResult:
    forecast: pd.DataFrame
    pv_forecast: float
    terminal_value: float
    pv_terminal_value: float
    enterprise_value: float
    equity_value: float
    value_per_share: float
    price_per_share: float

    @property
    def value_to_price(self) -> float:
        return self.value_per_share / self.price_per_share

    @property
    def tv_share_of_ev(self) -> float:
        return self.pv_terminal_value / self.enterprise_value


def build_forecast(fc: dict, tax_rate: float) -> pd.DataFrame:
    growth = np.array(fc["revenue_growth"], dtype=float)
    margin = np.array(fc["operating_margin"], dtype=float)
    years = np.arange(1, len(growth) + 1)

    revenue = fc["base_revenue"] * np.cumprod(1 + growth)
    ebit = revenue * margin
    nopat = ebit * (1 - tax_rate)
    da_pct = np.append(np.linspace(fc["da_pct_start"], fc["da_pct_end"], 10), fc["da_pct_end"])
    da = revenue * da_pct
    capex = fc["base_capex"] * np.cumprod(1 + growth)
    nwc = revenue * fc["nwc_pct_revenue"]
    d_nwc = np.diff(np.concatenate([[fc["base_nwc"]], nwc]))
    fcf = nopat + da - capex - d_nwc

    # terminal year: reinvestment consistent with growth g and return on new capital
    g, ronic = fc["terminal_growth"], fc.get("terminal_ronic")
    if ronic:
        fcf[-1] = nopat[-1] * (1 - g / ronic)

    return pd.DataFrame({
        "year": years, "fiscal_year": fc["base_year"] + years,
        "revenue_growth": growth, "revenue": revenue, "operating_margin": margin,
        "ebit": ebit, "nopat": nopat, "da_pct": da_pct, "d_and_a": da, "capex": capex,
        "nwc": nwc, "change_in_nwc": d_nwc, "fcf": fcf,
    })


def value_firm(cfg: dict, wacc: float, forecast_overrides: dict | None = None) -> DcfResult:
    fc = {**cfg["forecast"], **(forecast_overrides or {})}
    table = build_forecast(fc, cfg["tax_rate"])
    g = fc["terminal_growth"]
    if g >= wacc:
        raise ValueError(f"terminal growth {g:.2%} must be below WACC {wacc:.2%}")

    explicit = table.iloc[:10].copy()          # years 1..10
    fcf_terminal_year = table["fcf"].iloc[10]  # year 11

    e = fc.get("elapsed_fraction", 0.0)
    shift = e + (0.5 if fc.get("mid_year_convention") else 0.0)
    explicit["cash_flow"] = explicit["fcf"]
    explicit.loc[explicit.index[0], "cash_flow"] *= (1 - e)     # only the rest of FY2026
    explicit["discount_factor"] = (1 + wacc) ** (explicit["year"] - shift)
    explicit["pv_fcf"] = explicit["cash_flow"] / explicit["discount_factor"]

    tv = fcf_terminal_year / (wacc - g)
    pv_tv = tv / (1 + wacc) ** (10 - shift)
    pv_fc = explicit["pv_fcf"].sum()
    ev = pv_fc + pv_tv

    bs, mkt = cfg["balance_sheet"], cfg["market"]
    equity = ev - bs["debt"] + bs["cash"]
    table = table.merge(explicit[["year", "discount_factor", "pv_fcf"]], on="year", how="left")

    return DcfResult(table, pv_fc, tv, pv_tv, ev, equity,
                     equity / mkt["shares_outstanding"], mkt["price_per_share"])
