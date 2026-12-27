"""Robustness checks on top of the base DCF.

1. sensitivity_grid      : value per share for every (WACC, g) pair
2. operating_grid        : value per share when growth and margins shift up/down
3. run_scenarios         : researched bear / base / bull cases (from assumptions.yaml)
4. implied_margin_shift  : "reverse DCF" - what margin does the market price assume?
"""
import numpy as np
import pandas as pd
from scipy.optimize import brentq

from .dcf import value_firm


def sensitivity_grid(cfg: dict, waccs, growths) -> pd.DataFrame:
    """PSEUDOCODE
        for each WACC in the list (rows):
            for each terminal growth g in the list (columns):
                if g >= WACC: cell = blank (perpetuity formula breaks)
                else: cell = value per share with that WACC and g
    """
    out = pd.DataFrame(index=[f"{w:.2%}" for w in waccs], columns=[f"{g:.2%}" for g in growths], dtype=float)
    for w in waccs:
        for g in growths:
            if g < w:
                out.loc[f"{w:.2%}", f"{g:.2%}"] = value_firm(cfg, w, {"terminal_growth": g}).value_per_share
    out.index.name, out.columns.name = "WACC", "terminal g"
    return out


def operating_grid(cfg: dict, wacc: float, growth_shifts, margin_shifts) -> pd.DataFrame:
    """PSEUDOCODE
        for each growth shift (e.g. -1%, 0, +1%) added to EVERY forecast year's growth:
            for each margin shift (e.g. -1%, 0, +1%) added to EVERY year's margin:
                re-run the DCF and record value per share
        (terminal growth g is held fixed so only the operating story changes)
    """
    fc = cfg["forecast"]
    out = pd.DataFrame(index=[f"{s:+.1%}" for s in growth_shifts],
                       columns=[f"{m:+.1%}" for m in margin_shifts], dtype=float)
    for s in growth_shifts:
        for m in margin_shifts:
            over = {"revenue_growth": [x + s for x in fc["revenue_growth"]],
                    "operating_margin": [x + m for x in fc["operating_margin"]]}
            out.loc[f"{s:+.1%}", f"{m:+.1%}"] = value_firm(cfg, wacc, over).value_per_share
    out.index.name, out.columns.name = "growth shift", "margin shift"
    return out


def scenario_overrides(cfg: dict, spec: dict) -> dict:
    """Turn one scenario spec from assumptions.yaml into DCF overrides.

    PSEUDOCODE
        growth  = base growth path, plus the shift in years 2-10 (year 1 = guidance),
                  year 11 = the scenario's terminal growth g
        margins = base margin path, or a straight line from start (year 1) to end (year 10),
                  terminal year = end
        g       = the scenario's terminal growth rate
    """
    fc = cfg["forecast"]
    shift = spec["growth_shift_from_year2"]
    growth = [fc["revenue_growth"][0]] + [x + shift for x in fc["revenue_growth"][1:10]]
    growth.append(spec["terminal_growth"])        # year 11 grows at the scenario's g
    if spec.get("margin_path"):
        a, b = spec["margin_path"]["start"], spec["margin_path"]["end"]
        margin = [a + (b - a) * i / 9 for i in range(10)] + [b]
    else:
        margin = list(fc["operating_margin"])
    return {"revenue_growth": growth, "operating_margin": margin,
            "terminal_growth": spec["terminal_growth"]}


def run_scenarios(cfg: dict, wacc: float) -> pd.DataFrame:
    """PSEUDOCODE
        for each scenario in assumptions.yaml (bear / base / bull):
            build its growth, margin and g overrides -> DCF value per share
        probability-weighted value = sum(probability * value)
    """
    rows = []
    for name, spec in cfg["scenarios"].items():
        r = value_firm(cfg, wacc, scenario_overrides(cfg, spec))
        rows.append({"scenario": name, "probability": spec["probability"],
                     "terminal_g": spec["terminal_growth"],
                     "margin_yr10": scenario_overrides(cfg, spec)["operating_margin"][9],
                     "value_per_share": r.value_per_share,
                     "value_to_price": r.value_to_price})
    df = pd.DataFrame(rows)
    df.attrs["weighted_value"] = float((df["probability"] * df["value_per_share"]).sum())
    return df


def implied_margin_shift(cfg: dict, wacc: float) -> float:
    """Reverse DCF.

    PSEUDOCODE
        define f(shift) = DCF value per share with every margin + shift  -  market price
        find the shift where f(shift) = 0 (root-finding between -10 and +20 points)
        the market-implied margin path = our margins + shift
    """
    fc, price = cfg["forecast"], cfg["market"]["price_per_share"]

    def gap(shift: float) -> float:
        over = {"operating_margin": [x + shift for x in fc["operating_margin"]]}
        return value_firm(cfg, wacc, over).value_per_share - price

    return brentq(gap, -0.10, 0.20)


def implied_terminal_growth(cfg: dict, wacc: float) -> float:
    """Reverse DCF on g: which perpetual growth rate makes value = market price?"""
    price = cfg["market"]["price_per_share"]
    return brentq(lambda g: value_firm(cfg, wacc, {"terminal_growth": g}).value_per_share - price,
                  -0.05, wacc - 1e-4)
