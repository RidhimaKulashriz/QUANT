"""Half-life and Ornstein-Uhlenbeck (OU) estimation.

The half-life of mean reversion is the single number the backtest uses to size
the z-score window and the time stop. We estimate it two ways:

* ``half_life_ols`` -- linear regression of the spread change on the spread.
* ``fit_ou`` -- maximum-likelihood OU parameters, used by the OU method and by
  Bertram-style entry/exit levels.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def half_life_ols(spread: pd.Series) -> float:
    """Half-life from a linear AR(1) fit: delta = a + b * spread_lag.

    b must be negative (mean-reverting). Returns inf if not mean-reverting.
    """
    s = spread.dropna().values
    if len(s) < 5:
        return float("inf")
    lag = s[:-1]
    delta = s[1:] - s[:-1]
    # Solve delta = a + b*lag by least squares.
    A = np.vstack([lag, np.ones_like(lag)]).T
    beta, *_ = np.linalg.lstsq(A, delta, rcond=None)
    b = beta[0]
    if b >= 0:
        return float("inf")
    return float(-np.log(2.0) / b)


def fit_ou(spread: pd.Series, dt: float = 1.0) -> dict:
    """Maximum-likelihood OU fit: dX = theta*(mu - X) dt + sigma dW.

    Returns theta, mu, sigma, half_life, plus the implied AR(1) phi for checks.
    """
    s = spread.dropna().values.astype(float)
    if len(s) < 5:
        return {"theta": float("nan"), "mu": float("nan"), "sigma": float("nan"),
                "half_life": float("inf"), "phi": float("nan")}
    x_prev = s[:-1]
    x_next = s[1:]
    # OLS: x_next = c + phi * x_prev
    A = np.vstack([x_prev, np.ones_like(x_prev)]).T
    beta, *_ = np.linalg.lstsq(A, x_next, rcond=None)
    phi, c = float(beta[0]), float(beta[1])
    if phi <= 0 or phi >= 1:
        return {"theta": float("nan"), "mu": float("nan"), "sigma": float("nan"),
                "half_life": float("inf"), "phi": phi}
    resid = x_next - (c + phi * x_prev)
    sigma_eps = float(np.std(resid, ddof=2))
    theta = -np.log(phi) / dt
    mu = c / (1.0 - phi)
    # sigma from discrete OU variance: Var(eps) = sigma^2 (1-phi^2)/(2 theta)
    sigma = sigma_eps * np.sqrt(2.0 * theta / (1.0 - phi * phi))
    # Stationary sd of the OU process: sigma / sqrt(2 theta) = sigma_eps / sqrt(1 - phi^2).
    # This, not the diffusion sigma, is the unit of the z-score.
    sigma_stat = sigma_eps / np.sqrt(1.0 - phi * phi)
    half_life = np.log(2.0) / theta if theta > 0 else float("inf")
    return {
        "theta": float(theta),
        "mu": float(mu),
        "sigma": float(sigma),
        "sigma_stat": float(sigma_stat),
        "half_life": float(half_life),
        "phi": phi,
    }
