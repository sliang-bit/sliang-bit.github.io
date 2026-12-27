"""Run the full Home Depot valuation end to end.

    python run_valuation.py                     # uses config/assumptions.yaml
    python run_valuation.py --config my.yaml    # try your own assumptions

PSEUDOCODE
    1. load assumptions
    2. estimate beta from monthly prices (or use the override in the config)
    3. compute WACC
    4. build the 10-year forecast and value the firm
    5. robustness: WACC x g grid, growth x margin grid, scenarios, reverse DCF
    6. print a summary and write tables/charts to outputs/
"""
import argparse
from pathlib import Path

import numpy as np

from src.hd_valuation import analysis, beta as beta_mod, comps as comps_mod
from src.hd_valuation.config import DEFAULT_CONFIG, ROOT, load_assumptions
from src.hd_valuation.dcf import value_firm
from src.hd_valuation.wacc import compute_wacc

OUT = ROOT / "outputs"


def main(config_path: Path) -> None:
    cfg = load_assumptions(config_path)
    OUT.mkdir(exist_ok=True)

    # --- 1. beta -------------------------------------------------------------
    if not (ROOT / "data" / "monthly_prices.csv").exists():   # price data is not committed (licence)
        import subprocess, sys
        subprocess.run([sys.executable, str(ROOT / "scripts" / "fetch_public_data.py")], check=True)
    b = beta_mod.estimate_beta(beta_mod.load_monthly_prices())
    src = cfg["beta"]["source"]
    beta = b.beta if src == "regression" else float(src)
    if cfg["beta"].get("adjustment") == "blume":
        beta = 0.67 * beta + 0.33

    # --- 2. WACC -------------------------------------------------------------
    w = compute_wacc(cfg, beta)

    # --- 3. DCF --------------------------------------------------------------
    r = value_firm(cfg, w.wacc)
    r.forecast.to_csv(OUT / "forecast.csv", index=False)

    # --- 4. robustness -------------------------------------------------------
    waccs = w.wacc + np.array([-0.01, -0.005, 0, 0.005, 0.01])
    growths = [0.015, 0.02, 0.025, 0.03, 0.035]
    grid = analysis.sensitivity_grid(cfg, waccs, growths)
    op_grid = analysis.operating_grid(cfg, w.wacc, [-0.01, -0.005, 0, 0.005, 0.01],
                                      [-0.01, -0.005, 0, 0.005, 0.01])
    scen = analysis.run_scenarios(cfg, w.wacc)
    m_shift = analysis.implied_margin_shift(cfg, w.wacc)
    g_impl = analysis.implied_terminal_growth(cfg, w.wacc)
    grid.to_csv(OUT / "sensitivity_wacc_g.csv")
    op_grid.to_csv(OUT / "sensitivity_growth_margin.csv")
    scen.to_csv(OUT / "scenarios.csv", index=False)

    # --- 5. report -----------------------------------------------------------
    print(f"\n=== {cfg['company']['name']} ({cfg['company']['ticker']}) ===")
    print(f"Beta (OLS, {b.n_obs} months): {b.beta:.4f}  SE {b.beta_se:.3f}  "
          f"95% CI [{b.beta_ci95[0]:.2f}, {b.beta_ci95[1]:.2f}]  R^2 {b.r_squared:.3f}  "
          f"alpha p-value {b.alpha_pvalue:.2f}  (Blume-adjusted {b.blume_adjusted:.3f})")
    print(f"Cost of equity {w.cost_of_equity:.2%} | after-tax cost of debt {w.aftertax_cost_of_debt:.2%} "
          f"| weights E {w.weight_equity:.1%} / D {w.weight_debt:.1%} | WACC {w.wacc:.2%}")
    print(f"PV forecast FCF   ${r.pv_forecast:,.0f}M")
    print(f"PV terminal value ${r.pv_terminal_value:,.0f}M  ({r.tv_share_of_ev:.1%} of EV)")
    print(f"Enterprise value  ${r.enterprise_value:,.0f}M")
    print(f"Equity value      ${r.equity_value:,.0f}M")
    print(f"Value per share   ${r.value_per_share:.2f}  vs price ${r.price_per_share:.2f}  "
          f"({r.value_to_price:.1%} of price)")
    print("\nValue per share: WACC (rows) x terminal growth (columns)")
    print(grid.round(2).to_string())
    print("\nValue per share: revenue-growth shift (rows) x margin shift (columns)")
    print(op_grid.round(2).to_string())
    print("\nScenarios")
    print(scen.round(4).to_string(index=False))
    print(f"Probability-weighted value: ${scen.attrs['weighted_value']:.2f}")
    ct = comps_mod.comps_table(cfg["comps"])
    imp = comps_mod.implied_hd_prices(cfg["comps"])
    ct.to_csv(OUT / "comps.csv")
    print("\nTrading comparables (FY2026E, prices Nov 17, 2026)")
    print(ct.round(2).to_string())
    print(f"Implied HD price at Lowe's multiples: EV/EBITDA {imp['peer_ev_ebitda']:.1f}x -> "
          f"${imp['price_from_ev_ebitda']:.2f};  P/E {imp['peer_pe']:.1f}x -> ${imp['price_from_pe']:.2f}")
    print(f"\nReverse DCF: market price implies margins {m_shift:+.2%} above our path "
          f"(terminal margin {cfg['forecast']['operating_margin'][-1] + m_shift:.1%}), "
          f"or a perpetual growth rate of {g_impl:.2%} at our WACC.")

    try:
        from src.hd_valuation.charts import make_charts
        make_charts(r, grid, OUT, scen, imp)
        print(f"\nCharts and tables written to {OUT}")
    except ImportError:
        print("\n(matplotlib not installed: skipped charts)")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    main(p.parse_args().config)
