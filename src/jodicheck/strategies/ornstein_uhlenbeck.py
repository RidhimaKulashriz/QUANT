"""Ornstein-Uhlenbeck method with Bertram-style entry/exit bands.

The spread is modelled as an OU process, fit by maximum likelihood on the
training window. The symmetric trade band (enter at +-L, exit at 0) is chosen to
maximise expected net return *on the fitted OU*, subtracting the round-trip
cost. This is the Bertram (2010) idea: for a mean-reverting process with
proportional costs, the optimal rule is a no-trade band whose width depends on
the fit and the cost. We solve for L by simulation on the fitted process so the
choice is reproducible and uses the cost.
"""

from __future__ import annotations

from functools import lru_cache

import numpy as np
import pandas as pd

from ..stats.halflife import fit_ou
from .base import PairStrategy, StrategyResult


def _simulate_ou(phi: float, n: int, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    z = np.zeros(n)
    z[0] = 0.0
    for t in range(1, n):
        z[t] = phi * z[t - 1] + np.sqrt(1 - phi * phi) * rng.normal(0, 1)
    return z


def _band_net_return(phi: float, L: float, cost: float, stop_mult: float, seed: int) -> float:
    """Expected net return per unit time for a +-L band on the OU process.

    Enter long when z < -L, exit at 0; short when z > +L, exit at 0; hard stop
    at +-stop_mult*L. Each completed round trip pays a round-trip cost.
    """
    # 20,000 steps with a fixed seed: enough to rank bands, and fast enough
    # to run every window. Same seed => same band => reproducible results.
    z = _simulate_ou(phi, 20_000, seed)
    pos = 0          # +1 long spread, -1 short spread, 0 flat
    entry = 0.0
    profit = 0.0
    trades = 0
    for v in z:
        if pos == 0:
            if v <= -L:
                pos = 1
                entry = v
            elif v >= L:
                pos = -1
                entry = v
        else:
            target = 0.0
            stop = stop_mult * L
            if pos == 1 and (v >= target or v <= -stop):
                profit += (v - entry) - cost
                trades += 1
                pos = 0
            elif pos == -1 and (v <= target or v >= stop):
                profit += (entry - v) - cost
                trades += 1
                pos = 0
    return profit / len(z)


@lru_cache(maxsize=4096)
def ou_cost_in_z(cost_fraction: float, notional: float, sigma_stat: float) -> float:
    """Convert a cost given as a fraction of gross notional into z-units.

    The band is chosen in z-units, but costs are a fraction of notional in price units.
    A cost of c * notional in price units equals c * notional / sigma_stat in z-units.
    """
    return float(cost_fraction) * float(notional) / float(sigma_stat)


def _choose_band_cached(phi_r: float, cost_r: float, seed: int) -> tuple:
    best = _choose_band_uncached(phi_r, cost_r, seed)
    return (best["L"], best["net"])


def _choose_band(phi: float, cost: float, seed: int = 1) -> dict:
    """Cached band choice. Rounding keeps repeated windows from re-simulating."""
    L, net = _choose_band_cached(round(phi, 3), round(cost, 6), seed)
    return {"L": L, "net": net}


def _choose_band_uncached(phi: float, cost: float, seed: int = 1) -> dict:
    """Scan candidate bands and pick the one with the best net return/time."""
    best = {"L": 4.0, "net": -np.inf}
    for L in np.arange(0.5, 4.01, 0.25):
        net = _band_net_return(phi, L, cost, stop_mult=2.0, seed=seed)
        if net > best["net"]:
            best = {"L": float(L), "net": float(net)}
    return best


class OrnsteinUhlenbeckMethod(PairStrategy):
    name = "ornstein_uhlenbeck"

    def fit(self, train_x: pd.Series, train_y: pd.Series) -> OrnsteinUhlenbeckMethod:
        eg_hedge = float(np.polyfit(train_x.astype(float), train_y.astype(float), 1)[0])
        self._hedge = eg_hedge
        spread = train_y - eg_hedge * train_x
        self._ou = fit_ou(spread)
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
        spread = test_y - self._hedge * test_x
        mu = self._ou["mu"]
        sigma = self._ou["sigma_stat"]
        if not np.isfinite(sigma) or sigma <= 0 or not np.isfinite(self._ou["theta"]):
            # Not mean-reverting on training data: emit a flat z so the engine
            # never trades (honest: no signal).
            z = pd.Series(np.nan, index=test_x.index)
            return StrategyResult(
                name=self.name, spread=z, hedge=self._hedge,
                meta={"spread_is_z": True, "entry": 2.0, "exit": 0.0, "stop": 4.0},
                fit_info={"ou": self._ou, "usable": False},
            )
        z = (spread - mu) / sigma
        # Choose the band net of the round-trip cost.
        notional = float(np.nanmean(np.abs(train_y.values) + abs(self._hedge) * np.abs(train_x.values)))
        cost = max(ou_cost_in_z(cost_fraction, notional, sigma), 1e-4)
        band = _choose_band(self._ou["phi"], cost, seed=1)
        L = band["L"]
        return StrategyResult(
            name=self.name,
            spread=z,                 # already a z-score
            hedge=self._hedge,
            meta={
                "spread_is_z": True,
                "entry": float(L),
                "exit": 0.0,
                "stop": float(2.0 * L),
            },
            fit_info={"ou": self._ou, "band_L": L, "band_net": band["net"], "usable": True},
        )
