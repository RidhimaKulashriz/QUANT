"""GARCH(1,1) conditional volatility.

Used to make entry/exit thresholds volatility-aware: widen them when the pair's
spread is temporarily noisy, narrow them when it is calm. Fit by MLE assuming
standard-normal innovations.
"""

from __future__ import annotations

import numpy as np


def _neg_loglik(params: np.ndarray, r: np.ndarray) -> float:
    omega, alpha, beta = params
    # Keep the solver in a valid region.
    if omega <= 0 or alpha < 0 or beta < 0 or alpha + beta >= 0.999:
        return 1e12
    T = len(r)
    sigma2 = np.empty(T)
    # Initial variance = sample variance.
    sigma2[0] = np.var(r) + 1e-8
    for t in range(1, T):
        sigma2[t] = omega + alpha * r[t - 1] ** 2 + beta * sigma2[t - 1]
    ll = -0.5 * np.sum(np.log(2 * np.pi * sigma2) + (r**2) / sigma2)
    return -ll


def conditional_vol(returns: np.ndarray, params: dict) -> np.ndarray:
    """Return the GARCH(1,1) conditional standard deviation series."""
    r = np.asarray(returns, dtype=float)
    omega, alpha, beta = params["omega"], params["alpha"], params["beta"]
    T = len(r)
    sigma2 = np.empty(T)
    sigma2[0] = params.get("uncond_var", np.nanvar(r)) + 1e-8
    for t in range(1, T):
        prev = 0.0 if np.isnan(r[t - 1]) else r[t - 1]
        sigma2[t] = omega + alpha * prev**2 + beta * sigma2[t - 1]
    return np.sqrt(sigma2)


