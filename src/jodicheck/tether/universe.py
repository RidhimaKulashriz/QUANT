"""Synthetic universe with known answers (label: SYNTHETIC).

Three kinds of pair are planted, so every detection can be scored against the truth:

- true:   log-prices share a stochastic trend; the spread is stationary (AR(1)).
- fake:   two independent random walks. No relationship exists.
- broken: a true relationship that stops at `break_day`; afterwards the spread
          becomes a random walk (the link is severed).

Everything is generated from one seed, so the same seed gives the same universe.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class UniverseSpec:
    n_days: int = 1000
    n_true: int = 15
    n_fake: int = 15
    n_broken: int = 15
    break_day: int = 600
    daily_vol: float = 0.012     # common-trend shock sd
    spread_phi: float = 0.97     # AR(1) persistence of the true spread
    spread_sd: float = 0.02      # innovation sd of the spread
    beta: float = 1.0            # hedge ratio of the planted pairs
    seed: int = 0
    random_breaks: bool = False  # if True, each broken pair breaks on its own random day in [0.3T, 0.8T]


def generate(spec: UniverseSpec = UniverseSpec()) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return (prices, truth). prices are positive price levels; truth has one row per pair."""
    rng = np.random.default_rng(spec.seed)
    T = spec.n_days
    cols: dict[str, np.ndarray] = {}
    truth = []

    def walk(sd: float) -> np.ndarray:
        return np.cumsum(rng.normal(0.0, sd, T))

    for i in range(spec.n_true + spec.n_broken):
        kind = "true" if i < spec.n_true else "broken"
        common = walk(spec.daily_vol)
        eps = rng.normal(0.0, spec.spread_sd, T)
        spread = np.zeros(T)
        for t in range(1, T):
            spread[t] = spec.spread_phi * spread[t - 1] + eps[t]
        break_day = None
        if kind == "broken":
            break_day = spec.break_day
            if spec.random_breaks:
                break_day = int(rng.integers(int(0.3 * T), int(0.8 * T)))
            # After the break the spread is a random walk: the link is gone.
            for t in range(break_day, T):
                spread[t] = spread[t - 1] + eps[t]
        x = common
        y = 0.5 + spec.beta * common + spread
        name = f"{kind}_{i:02d}"
        cols[f"{name}_A"] = np.exp(x)
        cols[f"{name}_B"] = np.exp(y)
        truth.append({"pair": name, "kind": kind, "break_day": break_day, "beta": spec.beta})

    for j in range(spec.n_fake):
        name = f"fake_{j:02d}"
        cols[f"{name}_A"] = np.exp(walk(spec.daily_vol))
        cols[f"{name}_B"] = np.exp(walk(spec.daily_vol))
        truth.append({"pair": name, "kind": "fake", "break_day": None, "beta": None})

    prices = pd.DataFrame(cols, index=pd.RangeIndex(T, name="day"))
    return prices, pd.DataFrame(truth)
