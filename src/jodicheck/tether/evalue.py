"""Anytime-valid break alarm from an e-process (SYNTHETIC evaluation only).

Idea: fit an AR(1) to the spread on past data only (the first `train` days). For each new day,
standardise the one-step prediction residual x_t = (s_t - phi*s_{t-1}) / sigma. Under "no break"
the x_t are i.i.d. N(0,1), so the two-sided mixture

    e_t = e_{t-1} * [ 0.5*exp(lam*x_t - lam^2/2) + 0.5*exp(-lam*x_t - lam^2/2) ]

is a nonnegative martingale with mean 1. By Ville's inequality, P(sup_t e_t >= 1/alpha) <= alpha
for every stopping time, so an alarm at e_t >= 1/alpha keeps the false-alarm rate at or below alpha
however long we watch. The parameters are estimated from past data only, so this guarantee holds
only approximately; the simulation check in scripts/tether_evalue_report.py measures the gap.
"""
from __future__ import annotations

import numpy as np


def fit_ar1(s: np.ndarray) -> tuple[float, float]:
    """OLS AR(1) without intercept on the spread: returns (phi, sigma) of the innovations."""
    x, y = s[:-1], s[1:]
    phi = float(np.dot(x, y) / np.dot(x, x))
    resid = y - phi * x
    return phi, float(resid.std(ddof=1))


def evalue_log_path(s: np.ndarray, phi: float, sigma: float, start: int, lam: float = 0.5) -> np.ndarray:
    """log e_t for t in [start, len(s)). Uses s[:t+1] only at time t."""
    t = np.arange(start, len(s))
    x = (s[t] - phi * s[t - 1]) / sigma
    a = np.log(0.5) + lam * x - lam**2 / 2
    b = np.log(0.5) - lam * x - lam**2 / 2
    step = np.logaddexp(a, b)
    return np.cumsum(step)


def first_alarm(log_e: np.ndarray, alpha: float = 0.05) -> int | None:
    """Index into log_e of the first alarm (e_t >= 1/alpha), or None."""
    hit = np.nonzero(log_e >= np.log(1.0 / alpha))[0]
    return int(hit[0]) if hit.size else None
