"""GARCH(1,1) conditional volatility.

Used to make entry/exit thresholds volatility-aware: widen them when the pair's
spread is temporarily noisy, narrow them when it is calm. Fit by MLE assuming
standard-normal innovations.
"""

from __future__ import annotations

import numpy as np
from scipy.optimize import minimize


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


def fit_garch11(returns: np.ndarray) -> dict:
    r = np.asarray(returns, dtype=float)
    r = r[~np.isnan(r)]
    if len(r) < 10:
        return {"omega": np.nan, "alpha": np.nan, "beta": np.nan, "ok": False}
    # Uncond variance as a scale hint.
    var = np.var(r)
    x0 = np.array([0.05 * var, 0.08, 0.90])
    res = minimize(
        _neg_loglik, x0, args=(r,),
        method="L-BFGS-B",
        bounds=[(1e-8, None), (0, 0.5), (0, 0.99)],
    )
    omega, alpha, beta = res.x
    return {
        "omega": float(omega),
        "alpha": float(alpha),
        "beta": float(beta),
        "ok": bool(res.success) and (alpha + beta < 0.999),
        "uncond_var": float(omega / max(1.0 - alpha - beta, 1e-6)),
    }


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


def vol_adjust_factor(returns: np.ndarray, params: dict) -> np.ndarray:
    """Ratio of local GARCH vol to its long-run mean (clipped to [0.5, 3]).

    Multiply a z threshold by this to make it volatility-aware: when the pair
    is unusually noisy, require a bigger z before acting.
    """
    vol = conditional_vol(returns, params)
    mean_vol = np.nanmean(vol)
    if not np.isfinite(mean_vol) or mean_vol == 0:
        return np.ones_like(vol)
    factor = vol / mean_vol
    return np.clip(factor, 0.5, 3.0)
