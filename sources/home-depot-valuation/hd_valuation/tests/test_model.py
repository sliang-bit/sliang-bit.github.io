"""Checks that the Python model reproduces the Excel model and behaves sensibly.

Run:  python -m pytest -q
"""
from pathlib import Path

import pytest

from src.hd_valuation import analysis
from src.hd_valuation.beta import estimate_beta, load_monthly_prices
from src.hd_valuation.config import load_assumptions
from src.hd_valuation.dcf import value_firm
from src.hd_valuation.wacc import compute_wacc

EXCEL_BETA = 0.93354186483944   # sheet "2" K2 = SLOPE on public data (Yahoo, FRED)
EXCEL_WACC = 0.0857873550668794
EXCEL_VALUE_PER_SHARE = 227.332049083661  # Home_Depot_fixed.xlsx, sheet "4" B35


@pytest.fixture(scope="module")
def cfg():
    return load_assumptions()


PRICES = Path(__file__).resolve().parents[1] / "data" / "monthly_prices.csv"


@pytest.mark.skipif(not PRICES.exists(), reason="run scripts/fetch_public_data.py first (price data is not committed)")
def test_beta_matches_excel_regression():
    b = estimate_beta(load_monthly_prices())
    assert b.n_obs == 60
    assert b.beta == pytest.approx(EXCEL_BETA, abs=1e-4)   # sheet "2" K2 =SLOPE(...); Yahoo re-downloads differ at ~1e-7
    assert b.alpha == pytest.approx(-0.0062282150315257, abs=1e-5)   # sheet "2" L2 =INTERCEPT(...)


def test_wacc_matches_excel(cfg):
    assert compute_wacc(cfg, EXCEL_BETA).wacc == pytest.approx(EXCEL_WACC, abs=1e-12)


def test_value_matches_excel(cfg):
    r = value_firm(cfg, EXCEL_WACC)
    assert r.value_per_share == pytest.approx(EXCEL_VALUE_PER_SHARE, abs=0.01)


def test_terminal_value_uses_year11_fcf_and_g(cfg):
    """Guards against the original spreadsheet bug (growing FCF twice, using FCF growth as g)."""
    r = value_firm(cfg, EXCEL_WACC)
    fc = cfg["forecast"]
    g, ronic = fc["terminal_growth"], fc["terminal_ronic"]
    fcf11 = r.forecast["nopat"].iloc[10] * (1 - g / ronic)
    assert r.forecast["fcf"].iloc[10] == pytest.approx(fcf11)
    assert r.terminal_value == pytest.approx(fcf11 / (EXCEL_WACC - g))


def test_capex_covers_depreciation_in_terminal_year(cfg):
    f = value_firm(cfg, EXCEL_WACC).forecast
    assert f["capex"].iloc[-1] > f["d_and_a"].iloc[-1]


def test_stub_period_counts_only_rest_of_fy2026(cfg):
    full = value_firm(cfg, EXCEL_WACC, {"elapsed_fraction": 0.0})
    stub = value_firm(cfg, EXCEL_WACC)
    assert stub.forecast["pv_fcf"].iloc[0] < full.forecast["pv_fcf"].iloc[0]


def test_higher_wacc_lowers_value(cfg):
    assert value_firm(cfg, 0.11).value_per_share < value_firm(cfg, 0.09).value_per_share


def test_growth_above_wacc_is_rejected(cfg):
    with pytest.raises(ValueError):
        value_firm(cfg, 0.02)


def test_reverse_dcf_hits_market_price(cfg):
    shift = analysis.implied_margin_shift(cfg, EXCEL_WACC)
    over = {"operating_margin": [m + shift for m in cfg["forecast"]["operating_margin"]]}
    assert value_firm(cfg, EXCEL_WACC, over).value_per_share == pytest.approx(cfg["market"]["price_per_share"], abs=0.01)


def test_base_scenario_equals_base_case(cfg):
    scen = analysis.run_scenarios(cfg, EXCEL_WACC).set_index("scenario")
    assert scen.loc["base", "value_per_share"] == pytest.approx(EXCEL_VALUE_PER_SHARE, abs=0.01)
    assert scen.loc["bear", "value_per_share"] < scen.loc["base", "value_per_share"] < scen.loc["bull", "value_per_share"]


def test_comps_enterprise_value(cfg):
    from src.hd_valuation.comps import comps_table
    t = comps_table(cfg["comps"])
    low = cfg["comps"]["LOW"]
    assert t.loc["LOW", "ev"] == pytest.approx(low["price"] * low["shares"] + low["debt"] - low["cash"])
