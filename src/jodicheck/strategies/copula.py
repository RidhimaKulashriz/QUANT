"""Copula dependence method.

A copula separates the *marginal* behaviour of each stock from their *joint*
dependence. We convert each price to a pseudo-observation u=F(x), v=F(y) via
the empirical CDF, fit four copula families, pick the best by AIC, and trade the
gap between the observed v and the copula's predicted v given u.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

from .base import PairStrategy, StrategyResult


def _ecdf_against(train: np.ndarray, new: np.ndarray) -> np.ndarray:
    """Empirical CDF of each new value, using only the training sample."""
    s = np.sort(np.asarray(train, dtype=float))
    n = len(s)
    ranks = np.searchsorted(s, np.asarray(new, dtype=float), side="right")
    return np.clip((ranks + 0.5) / (n + 1), 1e-6, 1 - 1e-6)


def _pseudo_obs(a: np.ndarray, b: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    n = len(a)
    u = (stats.rankdata(a) - 0.5) / n
    v = (stats.rankdata(b) - 0.5) / n
    return u, v


def _kendall_tau(u: np.ndarray, v: np.ndarray) -> float:
    # Fast Kendall tau via the formula using ranks is overkill; use scipy.
    tau, _ = stats.kendalltau(u, v)
    return float(tau)


def _fit_families(u: np.ndarray, v: np.ndarray, tau: float) -> dict:
    out: dict[str, dict] = {}
    # Gaussian
    rho = np.clip(np.sin(np.pi * tau / 2.0), -0.999, 0.999)
    zu, zv = stats.norm.ppf(u), stats.norm.ppf(v)
    # bivariate normal copula LL
    cov = np.array([[1, rho], [rho, 1]])
    from scipy.stats import multivariate_normal as mvn

    logc = mvn.logpdf(np.column_stack([zu, zv]), mean=[0, 0], cov=cov)
    logc -= stats.norm.logpdf(zu) + stats.norm.logpdf(zv)
    ll_g = np.sum(logc)
    out["gaussian"] = {"aic": 2 * 1 - 2 * ll_g, "rho": float(rho), "ll": float(ll_g)}
    # Student-t (nu on a small grid)
    best_t = None
    for nu in (4, 6, 8, 10, 15, 25):
        tu, tv = stats.t.ppf(u, nu), stats.t.ppf(v, nu)
        rho_t = np.clip(np.sin(np.pi * tau / 2.0), -0.95, 0.95)
        covt = np.array([[1, rho_t], [rho_t, 1]])
        logc = mvn.logpdf(np.column_stack([tu, tv]), mean=[0, 0], cov=covt)
        logc -= stats.t.logpdf(tu, nu) + stats.t.logpdf(tv, nu)
        ll = np.sum(logc)
        aic = 2 * 2 - 2 * ll
        if best_t is None or aic < best_t["aic"]:
            best_t = {"aic": aic, "rho": float(rho_t), "nu": nu, "ll": float(ll)}
    out["student_t"] = best_t
    # Clayton (theta>0)
    theta_c = np.clip(2 * tau / (1 - tau), 1e-3, 20) if abs(tau) < 0.95 else 0.5
    c_c = (theta_c + 1) * (u * v) ** (-(theta_c + 1)) * (
        u ** (-theta_c) + v ** (-theta_c) - 1
    ) ** (-2 - 1 / theta_c)
    ll_c = np.sum(np.log(np.clip(c_c, 1e-12, None)))
    out["clayton"] = {"aic": 2 * 1 - 2 * ll_c, "theta": float(theta_c), "ll": float(ll_c)}
    # Gumbel (theta>=1)
    theta_g = np.clip(1.0 / (1 - tau), 1.0, 20) if abs(tau) < 0.95 else 1.5
    a = ((-np.log(u)) ** theta_g + (-np.log(v)) ** theta_g) ** (1.0 / theta_g)
    C = np.exp(-a)
    c_g = (
        C / (u * v) * a ** (2 - 2 / theta_g)
        * ((-np.log(u)) * (-np.log(v))) ** (theta_g - 1)
        * ((theta_g - 1) + a)
    )
    ll_gum = np.sum(np.log(np.clip(c_g, 1e-12, None)))
    out["gumbel"] = {"aic": 2 * 1 - 2 * ll_gum, "theta": float(theta_g), "ll": float(ll_gum)}
    return out


def _h_function(family: str, params: dict, u: np.ndarray, v: np.ndarray) -> np.ndarray:
    """Conditional CDF of V given U=u, h(v|u), for the chosen family."""
    if family == "gaussian":
        rho = params["rho"]
        zu, zv = stats.norm.ppf(u), stats.norm.ppf(v)
        z = (zv - rho * zu) / np.sqrt(1 - rho**2)
        return stats.norm.cdf(z)
    if family == "student_t":
        rho, nu = params["rho"], params["nu"]
        zu, zv = stats.t.ppf(u, nu), stats.t.ppf(v, nu)
        denom = np.sqrt((nu + zu**2) / (nu + 1) * (1 - rho**2))
        z = (zv - rho * zu) / denom
        return stats.t.cdf(z, nu)
    if family == "clayton":
        th = params["theta"]
        base = u ** (-th) + v ** (-th) - 1
        return u ** (-th - 1) * base ** (-(1 + 1 / th))
    if family == "gumbel":
        th = params["theta"]
        a = ((-np.log(u)) ** th + (-np.log(v)) ** th) ** (1.0 / th)
        C = np.exp(-a)
        return C / v * a ** (1 - 1 / th) * (-np.log(v)) ** (th - 1)
    raise ValueError(family)


class CopulaMethod(PairStrategy):
    name = "copula"

    def fit(self, train_x: pd.Series, train_y: pd.Series) -> CopulaMethod:
        u, v = _pseudo_obs(train_x.values, train_y.values)
        tau = _kendall_tau(u, v)
        self._families = _fit_families(u, v, tau)
        self._best = min(self._families, key=lambda k: self._families[k]["aic"])
        self._params = self._families[self._best]
        self._tau = tau
        return self

    def generate(
        self,
        train_x: pd.Series,
        train_y: pd.Series,
        test_x: pd.Series,
        test_y: pd.Series,
        z_window: int = 30,
        cost_fraction: float = 0.0,
        **kwargs: object,
    ) -> StrategyResult:
        # Rank each test value against the TRAINING sample only. Ranking inside the
        # test window would let future prices change today's rank (lookahead).
        u = _ecdf_against(train_x.values, test_x.values)
        v = _ecdf_against(train_y.values, test_y.values)
        # gap between observed v and copula-predicted v given u
        h = np.clip(_h_function(self._best, self._params, u, v), 1e-6, 1 - 1e-6)
        resid = v - h
        spread = pd.Series(resid, index=test_x.index)
        hedge = 1.0  # copula trades the rank gap, not a price hedge
        return StrategyResult(
            name=self.name,
            spread=spread,
            hedge=hedge,
            meta={"z_window": z_window},
            fit_info={
                "family": self._best,
                "aic": self._params["aic"],
                "tau": self._tau,
                "params": {k: self._params.get(k) for k in ("rho", "theta", "nu")},
            },
        )
