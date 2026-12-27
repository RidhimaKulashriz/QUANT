"""Copula pair signal must be built on RETURNS, not price levels (SYNTHETIC data).

Price-level ranks are taken against the training sample. When test prices move outside the
training range, every rank pins to 0 or 1, so the copula signal goes flat and carries no
information. Returns are stationary, so their ranks stay informative.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from jodicheck.strategies.copula import CopulaMethod  # noqa: E402


def _pair(seed: int = 7, n_train: int = 300, n_test: int = 200) -> tuple[pd.Series, ...]:
    """Two stocks sharing a factor, both drifting DOWN steadily across the split.

    The trend is in the whole series, so there is no jump at the split, and test prices
    fall below the training minimum (outside the training range).
    """
    rng = np.random.default_rng(seed)
    n = n_train + n_test
    f = rng.normal(0, 0.01, n)
    rx = f + rng.normal(0, 0.004, n) - 0.02
    ry = f + rng.normal(0, 0.004, n) - 0.02
    x = pd.Series(100.0 * np.exp(np.cumsum(rx)))
    y = pd.Series(50.0 * np.exp(np.cumsum(ry)))
    return (x.iloc[:n_train], y.iloc[:n_train], x.iloc[n_train:], y.iloc[n_train:])


def test_copula_signal_does_not_saturate_outside_training_range():
    trx, try_, tex, tey = _pair()
    assert (tex < trx.min()).all(), "all test prices should be below the training range"
    m = CopulaMethod().fit(trx, try_)
    res = m.generate(trx, try_, tex, tey)
    s = res.spread.values
    assert np.isfinite(s).all()
    assert np.std(np.diff(s)) > 1e-6, "copula signal went flat (price-level ranks saturated)"


def test_copula_signal_built_from_returns_is_scale_free():
    trx, try_, tex, tey = _pair(seed=11)
    a = CopulaMethod().fit(trx, try_).generate(trx, try_, tex, tey).spread.values
    k = 37.0
    b = CopulaMethod().fit(trx * k, try_ * 0.5).generate(
        trx * k, try_ * 0.5, tex * k, tey * 0.5
    ).spread.values
    assert np.allclose(a, b, atol=1e-9), "a return-based signal must not depend on price level"
