"""Labelled synthetic price data.

This is *made-up* data, clearly labelled as such. It is used for tests, the
demo, and the lookahead/reproducibility guarantees. It is NEVER presented as
real NSE data and never used to claim a real result.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def _trading_dates(n: int, start: str = "2018-01-01") -> pd.DatetimeIndex:
    """Weekday-only business days, ~252 per year."""
    idx = pd.bdate_range(start, periods=n)
    return idx


def make_cointegrated_pair(
    n: int = 1260,
    *,
    seed: int = 0,
    beta: float = 1.5,
    alpha: float = 10.0,
    half_life: float = 15.0,
    sigma: float = 1.0,
    start: str = "2018-01-01",
    ticker_x: str = "X",
    ticker_y: str = "Y",
) -> pd.DataFrame:
    """Return a *cointegrated* pair: y = alpha + beta*x + e, e mean-reverting.

    The spread e_t follows an AR(1) with the requested half-life, so the pair
    is cointegrated with hedge ratio ``beta`` by construction. Used to test
    that selection finds true cointegration.
    """
    rng = np.random.default_rng(seed)
    dates = _trading_dates(n, start)
    x = 100.0 + np.cumsum(rng.normal(0.02, sigma, size=n))
    # AR(1) spread with given half-life: phi = 0.5**(1/hl)
    phi = 0.5 ** (1.0 / max(half_life, 0.5))
    e = np.zeros(n)
    for t in range(1, n):
        e[t] = phi * e[t - 1] + rng.normal(0.0, sigma)
    y = alpha + beta * x + e
    return pd.DataFrame(
        {ticker_x: x, ticker_y: y}, index=dates
    )


def make_random_walks(
    n: int = 1260,
    *,
    seed: int = 1,
    start: str = "2018-01-01",
    ticker_x: str = "A",
    ticker_y: str = "B",
) -> pd.DataFrame:
    """Two *independent* random walks. Not cointegrated by construction.

    Used to measure the false-positive rate of the selection pipeline.
    """
    rng = np.random.default_rng(seed)
    dates = _trading_dates(n, start)
    x = 100.0 + np.cumsum(rng.normal(0.02, 1.0, size=n))
    y = 100.0 + np.cumsum(rng.normal(0.02, 1.0, size=n))
    return pd.DataFrame({ticker_x: x, ticker_y: y}, index=dates)


def make_dataset(
    seed: int = 7,
    n_pairs: int = 4,
    n: int = 1260,
    start: str = "2018-01-01",
) -> pd.DataFrame:
    """A multi-column synthetic panel for demos.

    Half the columns are cointegrated with a 'lead' column, half are random
    walks. Column names are explicit so nothing is mistaken for real data.
    """
    rng = np.random.default_rng(seed)
    dates = _trading_dates(n, start)
    df = pd.DataFrame(index=dates)
    # lead random walk
    lead = 100.0 + np.cumsum(rng.normal(0.02, 1.0, size=n))
    df["LEAD"] = lead
    for i in range(n_pairs):
        if i % 2 == 0:
            phi = 0.5 ** (1.0 / (10 + i * 3))
            e = np.zeros(n)
            for t in range(1, n):
                e[t] = phi * e[t - 1] + rng.normal(0, 1.0)
            df[f"PAIR{i}"] = (20 + (i + 1) * 0.8) * lead + e
        else:
            df[f"PAIR{i}"] = 100.0 + np.cumsum(rng.normal(0.02, 1.0, size=n))
    return df
