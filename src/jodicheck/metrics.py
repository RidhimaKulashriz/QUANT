"""Performance and risk metrics.

All functions take daily net returns as a pandas Series. Annualisation uses
252 trading days, the usual NSE convention. Each function is small on purpose
so a beginner can read it.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

TRADING_DAYS = 252


def annual_return(r: pd.Series) -> float:
    r = r.dropna()
    if len(r) == 0:
        return float("nan")
    growth = float(np.prod(1.0 + r.values))
    return growth ** (TRADING_DAYS / len(r)) - 1.0


def annual_vol(r: pd.Series) -> float:
    return float(r.std(ddof=1) * np.sqrt(TRADING_DAYS))


def sharpe(r: pd.Series, rf_annual: float = 0.0) -> float:
    vol = annual_vol(r)
    if not np.isfinite(vol) or vol == 0:
        return float("nan")
    excess = r - rf_annual / TRADING_DAYS
    return float(excess.mean() * TRADING_DAYS / (excess.std(ddof=1) * np.sqrt(TRADING_DAYS)))


def sortino(r: pd.Series, rf_annual: float = 0.0) -> float:
    excess = r - rf_annual / TRADING_DAYS
    downside = np.minimum(excess, 0.0)
    dd = np.sqrt(np.mean(downside ** 2)) * np.sqrt(TRADING_DAYS)
    if dd == 0:
        return float("nan")
    return float(excess.mean() * TRADING_DAYS / dd)


def max_drawdown(r: pd.Series) -> float:
    eq = (1.0 + r.fillna(0.0)).cumprod()
    peak = eq.cummax()
    return float((eq / peak - 1.0).min())


def beta(r: pd.Series, market: pd.Series) -> float:
    both = pd.concat([r, market], axis=1).dropna()
    if len(both) < 20:
        return float("nan")
    cov = np.cov(both.iloc[:, 0], both.iloc[:, 1], ddof=1)
    return float(cov[0, 1] / cov[1, 1])


def value_at_risk(r: pd.Series, conf: float = 0.95) -> float:
    """Historical VaR as a positive loss fraction (95% = 5th percentile)."""
    return float(-np.quantile(r.dropna(), 1 - conf))


def expected_shortfall(r: pd.Series, conf: float = 0.95) -> float:
    x = r.dropna().values
    cut = np.quantile(x, 1 - conf)
    tail = x[x <= cut]
    return float(-tail.mean()) if len(tail) else float("nan")


def summary(r: pd.Series, market: pd.Series | None = None, turnover: pd.Series | None = None,
            n_trades: int = 0, holding_days: float = float("nan")) -> dict:
    out = {
        "return_ann": annual_return(r),
        "vol_ann": annual_vol(r),
        "sharpe": sharpe(r),
        "sortino": sortino(r),
        "max_drawdown": max_drawdown(r),
        "n_trades": int(n_trades),
        "avg_holding_days": float(holding_days),
        "turnover_ann": float(turnover.sum() * TRADING_DAYS / max(len(r), 1)) if turnover is not None else float("nan"),
        "total_return": float((1.0 + r.fillna(0.0)).prod() - 1.0),
        "var_95": value_at_risk(r),
        "es_95": expected_shortfall(r),
    }
    out["beta_nifty"] = beta(r, market) if market is not None else float("nan")
    return out
