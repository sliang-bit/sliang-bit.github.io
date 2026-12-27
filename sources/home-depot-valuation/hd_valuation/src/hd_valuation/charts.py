"""Charts for the README / report.

PSEUDOCODE
    chart 1: bars of yearly FCF and PV of FCF (shows how discounting shrinks later years)
    chart 2: heatmap of the WACC x g grid with each cell labelled
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def make_charts(result, grid, out: Path, scenarios=None, implied=None) -> None:
    f = result.forecast.iloc[:10]
    fig, ax = plt.subplots(figsize=(8, 4))
    x = np.arange(len(f))
    ax.bar(x - 0.2, f["fcf"], width=0.4, label="FCF", color="#4C72B0")
    ax.bar(x + 0.2, f["pv_fcf"], width=0.4, label="PV of FCF", color="#A3B8D6")
    ax.set_xticks(x, f["fiscal_year"])
    ax.set_ylabel("$ millions")
    ax.set_title("Forecast free cash flow and its present value")
    ax.legend(frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(out / "fcf_forecast.png", dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(6, 4.5))
    vals = grid.to_numpy(dtype=float)
    im = ax.imshow(vals, cmap="Blues")
    ax.set_xticks(range(grid.shape[1]), grid.columns)
    ax.set_yticks(range(grid.shape[0]), grid.index)
    ax.set_xlabel("terminal growth g")
    ax.set_ylabel("WACC")
    for i in range(vals.shape[0]):
        for j in range(vals.shape[1]):
            if not np.isnan(vals[i, j]):
                ax.text(j, i, f"${vals[i, j]:.0f}", ha="center", va="center",
                        color="white" if vals[i, j] > np.nanmean(vals) else "black", fontsize=9)
    ax.set_title(f"Value per share (market price ${result.price_per_share:.0f})")
    fig.colorbar(im, ax=ax, shrink=0.8)
    fig.tight_layout()
    fig.savefig(out / "sensitivity_heatmap.png", dpi=150)
    plt.close(fig)
    if scenarios is not None and implied is not None:
        football_field(result, grid, scenarios, implied, out)


def football_field(result, grid, scenarios, implied, out: Path) -> None:
    """PSEUDOCODE
        one horizontal bar per method, spanning its low-high value per share:
            DCF sensitivity (WACC +/-1pt, g 1.5-3.5%), DCF scenarios (bear-bull),
            Lowe's EV/EBITDA and P/E (single points shown as thin bars)
        vertical line at the market price
    """
    vals = grid.to_numpy(dtype=float)
    bars = [
        ("DCF: WACC x g grid", np.nanmin(vals), np.nanmax(vals)),
        ("DCF: bear to bull", scenarios["value_per_share"].min(), scenarios["value_per_share"].max()),
        ("Lowe's EV/EBITDA", implied["price_from_ev_ebitda"] - 1, implied["price_from_ev_ebitda"] + 1),
        ("Lowe's P/E", implied["price_from_pe"] - 1, implied["price_from_pe"] + 1),
    ]
    fig, ax = plt.subplots(figsize=(8, 3.2))
    for i, (label, lo, hi) in enumerate(bars):
        ax.barh(i, hi - lo, left=lo, color="#4C72B0", height=0.5)
        ax.text(hi + 4, i, f"${lo:.0f}-{hi:.0f}" if hi - lo > 3 else f"${(lo + hi) / 2:.0f}", va="center", fontsize=9)
    ax.set_xlim(min(b[1] for b in bars) - 20, result.price_per_share + 40)
    ax.axvline(result.price_per_share, color="#C44E52", ls="--")
    ax.text(result.price_per_share + 3, -0.3, f"market price ${result.price_per_share:.0f}", color="#C44E52", fontsize=9)
    ax.set_yticks(range(len(bars)), [b[0] for b in bars])
    ax.invert_yaxis()
    ax.set_xlabel("value per share ($)")
    ax.set_title("Valuation summary")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(out / "football_field.png", dpi=150)
    plt.close(fig)
