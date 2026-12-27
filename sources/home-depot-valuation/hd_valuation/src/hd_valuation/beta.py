"""Estimate CAPM beta from monthly prices (sheet "2" in the Excel model).

Model:  (R_HD - R_f) = alpha + beta * (R_M - R_f) + error

PSEUDOCODE
    load monthly prices: HD price, S&P 500 level, 1-month T-bill (% per year)
    simple return_t      = price_t / price_{t-1} - 1           (for HD and S&P 500)
    monthly risk-free_t  = T-bill_t / 100 / 12
    excess returns       = return - risk-free
    run OLS: y = HD excess, X = [1, market excess]
        coefficients b   = (X'X)^-1 X'y        -> alpha, beta
        residuals e      = y - X b
        sigma^2          = e'e / (n - 2)
        standard errors  = sqrt(diag(sigma^2 * (X'X)^-1))
        t-stat           = coefficient / standard error
        95% CI           = coefficient +/- t_crit(0.975, n-2) * standard error
        R^2              = 1 - SSE / SST
    optional Blume adjustment: beta_adj = 0.67 * beta + 0.33
      (pulls estimates toward 1, because betas tend to revert to the market average)
"""
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

from .config import ROOT


@dataclass
class BetaResult:
    alpha: float
    beta: float
    beta_se: float
    beta_ci95: tuple[float, float]
    alpha_pvalue: float
    r_squared: float
    n_obs: int

    @property
    def blume_adjusted(self) -> float:
        return 0.67 * self.beta + 0.33


def load_monthly_prices(path: Path | str = ROOT / "data" / "monthly_prices.csv") -> pd.DataFrame:
    return pd.read_csv(path, parse_dates=["date"]).sort_values("date").reset_index(drop=True)


def excess_returns(prices: pd.DataFrame) -> pd.DataFrame:
    df = prices.copy()
    df["rf_monthly"] = df["tbill_annual_pct"] / 1200          # % per year -> decimal per month
    df["r_hd"] = df["hd_price"].pct_change()
    df["r_mkt"] = df["sp500"].pct_change()
    df["ex_hd"] = df["r_hd"] - df["rf_monthly"]
    df["ex_mkt"] = df["r_mkt"] - df["rf_monthly"]
    return df.dropna(subset=["ex_hd", "ex_mkt"])


def estimate_beta(prices: pd.DataFrame) -> BetaResult:
    df = excess_returns(prices)
    y = df["ex_hd"].to_numpy()
    X = np.column_stack([np.ones(len(df)), df["ex_mkt"].to_numpy()])
    n, k = X.shape

    xtx_inv = np.linalg.inv(X.T @ X)
    coef = xtx_inv @ X.T @ y                     # [alpha, beta]
    resid = y - X @ coef
    sigma2 = resid @ resid / (n - k)
    se = np.sqrt(np.diag(sigma2 * xtx_inv))
    t_crit = stats.t.ppf(0.975, n - k)
    t_alpha = coef[0] / se[0]
    r2 = 1 - (resid @ resid) / ((y - y.mean()) @ (y - y.mean()))

    return BetaResult(
        alpha=coef[0],
        beta=coef[1],
        beta_se=se[1],
        beta_ci95=(coef[1] - t_crit * se[1], coef[1] + t_crit * se[1]),
        alpha_pvalue=2 * (1 - stats.t.cdf(abs(t_alpha), n - k)),
        r_squared=r2,
        n_obs=n,
    )
