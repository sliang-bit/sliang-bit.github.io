"""Weighted average cost of capital (sheet "3" in the Excel model).

PSEUDOCODE
    cost of equity       = risk-free + beta * equity risk premium            (CAPM)
    default spread       = look up the credit rating in the spread table
    pre-tax cost of debt = risk-free + default spread
    after-tax cost       = pre-tax cost of debt * (1 - tax rate)
    market value equity  = price per share * shares outstanding
    debt                 = book value of debt (proxy for market value)
    weights              = E / (D + E)  and  D / (D + E)
    WACC                 = wE * cost of equity + wD * after-tax cost of debt
"""
from dataclasses import dataclass


@dataclass
class WaccResult:
    cost_of_equity: float
    pretax_cost_of_debt: float
    aftertax_cost_of_debt: float
    equity_value: float
    debt_value: float
    weight_equity: float
    weight_debt: float
    wacc: float


def compute_wacc(cfg: dict, beta: float) -> WaccResult:
    mkt, credit = cfg["market"], cfg["credit"]
    rf, erp, tax = mkt["risk_free_rate"], mkt["equity_risk_premium"], cfg["tax_rate"]

    ke = rf + beta * erp
    spread = credit["spread_table"][credit["rating"]]
    kd_pre = rf + spread
    kd_post = kd_pre * (1 - tax)

    E = mkt["price_per_share"] * mkt["shares_outstanding"]
    D = cfg["balance_sheet"]["debt"]
    wE, wD = E / (D + E), D / (D + E)

    return WaccResult(ke, kd_pre, kd_post, E, D, wE, wD, wE * ke + wD * kd_post)
