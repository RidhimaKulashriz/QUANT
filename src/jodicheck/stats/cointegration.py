"""Cointegration tests: Engle-Granger and Johansen.

Both are needed: Engle-Granger gives a usable hedge ratio for a pair, and
Johansen confirms the relationship for baskets of 3-4 stocks.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from statsmodels.tsa.stattools import coint


@dataclass
class EngleGrangerResult:
    hedge_ratio: float          # slope of y on x (y = a + b*x + e)
    intercept: float
    spread: pd.Series
    adf_stat: float
    adf_p: float                # p of the residuals' ADF test (low = cointegrated)
    t_stat: float
    coint_p: float              # Engle-Granger p-value (MacKinnon), the one we test on


def engle_granger(y: pd.Series, x: pd.Series) -> EngleGrangerResult:
    """OLS hedge ratio and cointegration p-value for the pair (y, x)."""
    y = y.astype(float)
    x = x.astype(float)
    # statsmodels coint returns (t_stat, p_value, crit_values)
    t_stat, p_value, _ = coint(y, x)
    # Recompute the OLS fit ourselves so we own the spread and hedge ratio.
    xc = sm_add_const(x)
    beta, *_ = np.linalg.lstsq(xc.values, y.values, rcond=None)
    intercept, hedge = float(beta[0]), float(beta[1])
    spread = y - (intercept + hedge * x)
    adf_s, adf_p = _adf_resid(spread)
    return EngleGrangerResult(hedge, intercept, spread, adf_s, adf_p, float(t_stat), float(p_value))


def _adf_resid(spread: pd.Series) -> tuple[float, float]:
    from statsmodels.tsa.stattools import adfuller

    res = adfuller(spread.dropna(), autolag="AIC")  # tuple return; see note
    return float(res[0]), float(res[1])


def sm_add_const(s: pd.Series) -> pd.DataFrame:
    df = s.to_frame("x")
    df["const"] = 1.0
    return df[["const", "x"]]


def johansen_rank(panel: pd.DataFrame, det_order: int = 0, k_ar_diff: int = 1) -> dict:
    """Return cointegration rank info for a basket (3-4 columns).

    Uses the trace statistic against the 5% critical value. ``rank>=1`` means
    at least one cointegrating relation exists.
    """
    from statsmodels.tsa.vector_ar.vecm import coint_johansen

    data = panel.astype(float).dropna()
    if data.shape[0] < 20 or data.shape[1] < 2:
        return {"n": data.shape[0], "rank": 0, "trace": [], "cv_5pct": [], "ok": False}
    res = coint_johansen(data.values, det_order, k_ar_diff)
    trace = list(res.lr1)          # trace statistic per rank hypothesis
    cv = list(res.cvt[:, 1])       # 5% critical values
    rank = int(sum(1 for t, c in zip(trace, cv, strict=True) if t > c))
    return {
        "n": data.shape[0],
        "rank": rank,
        "trace": [float(x) for x in trace],
        "cv_5pct": [float(x) for x in cv],
        "ok": rank >= 1,
    }
