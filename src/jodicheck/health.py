"""Health label for a pair, and a test of whether the label means anything.

Points (one each, checked on the latest 252 allowed days):
  1. Engle-Granger p < 0.05                 -> the pair still looks cointegrated
  2. half-life between 2 and 40 days        -> the gap still pulls back at a useful speed
  3. hedge ratio within 25% of its value 2 years earlier -> the link has not drifted
  4. latest gap within 3 standard deviations of its recent mean -> nothing has blown up

Labels: 4 = Healthy, 2-3 = Weakening, 0-1 = Broken.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from .stats.cointegration import engle_granger
from .stats.halflife import half_life_ols

POINT_TEXT = {
    "coint": "The Engle-Granger test still finds a long-run link (p < 0.05).",
    "halflife": "The gap pulls back to normal in 2 to 40 trading days.",
    "hedge": "The hedge ratio is within 25% of its value two years earlier.",
    "gap": "The latest gap is within 3 standard deviations of its recent average.",
}


@dataclass
class HealthResult:
    points: int
    label: str
    detail: dict = field(default_factory=dict)
    explanations: dict = field(default_factory=dict)


def label_from_points(points: int) -> str:
    if points >= 4:
        return "Healthy"
    if points >= 2:
        return "Weakening"
    return "Broken"


def health_label(x: pd.Series, y: pd.Series, lookback: int = 252, prior_gap: int = 504,
                 p_max: float = 0.05, sd_limit: float = 3.0) -> HealthResult:
    """Label the pair using the last ``lookback`` days of (x, y).

    ``x`` and ``y`` must end on the as-of date. Nothing after it is read.
    """
    x = x.dropna()
    y = y.dropna()
    common = x.index.intersection(y.index)
    x, y = x.loc[common], y.loc[common]
    if len(x) < lookback + prior_gap // 2:
        return HealthResult(0, "Broken", {"note": "not enough history"},
                            {"note": "Not enough history to judge this pair."})
    xr, yr = x.iloc[-lookback:], y.iloc[-lookback:]
    eg = engle_granger(np.log(yr), np.log(xr))
    hl = half_life_ols(eg.spread)
    # Hedge two years back: use the window that ended about 504 days before the as-of date.
    x_prev = x.iloc[-(lookback + prior_gap):-prior_gap] if prior_gap else x.iloc[:lookback]
    y_prev = y.iloc[-(lookback + prior_gap):-prior_gap] if prior_gap else y.iloc[:lookback]
    eg_prev = engle_granger(np.log(y_prev), np.log(x_prev))
    hedge_now, hedge_prev = eg.hedge_ratio, eg_prev.hedge_ratio
    hedge_ok = bool(hedge_prev != 0 and abs(hedge_now - hedge_prev) / abs(hedge_prev) <= 0.25)
    gap = eg.spread
    sd = gap.std(ddof=1)
    z_latest = float((gap.iloc[-1] - gap.mean()) / sd) if sd > 0 else np.inf
    p_ok = bool(eg.coint_p < p_max)
    hl_ok = bool(2 <= hl <= 40)
    gap_ok = bool(abs(z_latest) <= sd_limit)
    points = int(p_ok) + int(hl_ok) + int(hedge_ok) + int(gap_ok)
    checks = {"coint": p_ok, "halflife": hl_ok, "hedge": hedge_ok, "gap": gap_ok}
    detail = {
        "coint_p": float(eg.coint_p), "half_life_days": float(hl),
        "hedge_now": float(hedge_now), "hedge_2y_ago": float(hedge_prev),
        "gap_z_latest": z_latest,
    }
    expl = {k: POINT_TEXT[k] + ("  Passed." if v else "  Not passed.") for k, v in checks.items()}
    return HealthResult(points, label_from_points(points), detail, expl)


def cusum_breaks(spread: pd.Series, k: float = 0.5, h: float = 5.0, train_len: int = 252) -> pd.DatetimeIndex:
    """Two-sided CUSUM on standardised gap changes after a training window.

    The mean and sd come from the first ``train_len`` days only, so the test
    does not peek. Returns the dates where the cumulative sum crosses ``h``.
    """
    s = spread.dropna()
    if len(s) <= train_len + 5:
        return pd.DatetimeIndex([])
    mu = s.iloc[:train_len].mean()
    sd = s.iloc[:train_len].std(ddof=1)
    if not np.isfinite(sd) or sd == 0:
        return pd.DatetimeIndex([])
    z = ((s - mu) / sd).values
    pos = neg = 0.0
    hits = []
    for i in range(train_len, len(z)):
        pos = max(0.0, pos + z[i] - k)
        neg = min(0.0, neg + z[i] + k)
        if pos > h or neg < -h:
            hits.append(s.index[i])
            pos = neg = 0.0
    return pd.DatetimeIndex(hits)
