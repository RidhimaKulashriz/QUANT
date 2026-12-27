"""Hurst exponent via the rescaled-range (R/S) method.

H close to 0.5 means a random walk (no memory). H > 0.5 means trending,
H < 0.5 means mean-reverting. Pairs we trade should have H < 0.5 on the
spread.
"""

from __future__ import annotations

import numpy as np


def hurst_exponent(series, max_lag: int = 20) -> float:
    s = np.asarray(series, dtype=float)
    s = s[~np.isnan(s)]
    n = len(s)
    if n < 2 * max_lag:
        max_lag = max(2, n // 2)
    lags = range(2, max(3, max_lag))
    rs_vals = []
    for lag in lags:
        # Split into non-overlapping windows of length `lag`.
        n_windows = n // lag
        if n_windows < 1:
            continue
        rs = []
        for start in range(0, n_windows * lag, lag):
            window = s[start : start + lag]
            if len(window) < 2:
                continue
            mean = window.mean()
            cumdev = np.cumsum(window - mean)
            r = np.max(cumdev) - np.min(cumdev)
            std = np.std(window, ddof=0)
            if std > 0:
                rs.append(r / std)
        if rs:
            rs_vals.append(np.mean(rs))
    if len(rs_vals) < 2:
        return float("nan")
    # Slope of log(RS) vs log(lag) is the Hurst exponent.
    x = np.log(list(lags)[: len(rs_vals)])
    y = np.log(rs_vals)
    slope = np.polyfit(x, y, 1)[0]
    return float(slope)
