"""Hedge sizing must give equal dollars per leg at entry, whatever the price levels (SYNTHETIC data).

A hedge h means: long 1 unit of y, short h units of x. Dollars at entry are y0 and h*x0.
Equal dollars means h*x0 == y0 for Distance and Copula. For PCA the hedge is a return beta,
so the dollars should satisfy h*x0 == beta*y0.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from jodicheck.strategies.copula import CopulaMethod  # noqa: E402
from jodicheck.strategies.distance import DistanceMethod  # noqa: E402
from jodicheck.strategies.pca import PCAMethod  # noqa: E402


def make_panel(px0: float, py0: float, seed: int = 3, n: int = 500) -> pd.DataFrame:
    """Columns x, y (a true pair) and z1..z3 (basket for PCA). Returns are the same for any price level."""
    rng = np.random.default_rng(seed)
    f = rng.normal(0, 0.01, n)
    rx = f + rng.normal(0, 0.004, n)
    ry = 1.0 * f + rng.normal(0, 0.004, n)
    cols = {"x": px0 * np.exp(np.cumsum(rx)), "y": py0 * np.exp(np.cumsum(ry))}
    for k in range(1, 4):
        cols[f"z{k}"] = 100.0 * np.exp(np.cumsum(f * (0.8 + 0.1 * k) + rng.normal(0, 0.004, n)))
    idx = pd.RangeIndex(n, name="day")
    return pd.DataFrame(cols, index=idx)


SPLIT = 250


def _split(panel):
    return panel.iloc[:SPLIT], panel.iloc[SPLIT:]


@pytest.mark.parametrize("px0,py0", [(10.0, 5000.0), (5000.0, 10.0)])
def test_distance_hedge_gives_equal_dollars_at_entry(px0, py0):
    panel = make_panel(px0, py0)
    tr, te = _split(panel)
    r = DistanceMethod().generate(tr["x"], tr["y"], te["x"], te["y"])
    x0, y0 = tr["x"].iloc[-1], tr["y"].iloc[-1]        # last training close: known at entry
    assert r.hedge * x0 == pytest.approx(y0, rel=1e-6)


def test_distance_hedge_equals_last_close_ratio_for_equal_starting_prices():
    # Control: equal starting prices. The hedge is the last-close ratio (not 1 by definition:
    # the two paths drift apart during training), which is the equal-dollar rule at entry.
    panel = make_panel(100.0, 100.0)
    tr, te = _split(panel)
    r = DistanceMethod().generate(tr["x"], tr["y"], te["x"], te["y"])
    assert r.hedge == pytest.approx(tr["y"].iloc[-1] / tr["x"].iloc[-1], rel=1e-9)


@pytest.mark.parametrize("px0,py0", [(10.0, 5000.0), (5000.0, 10.0)])
def test_copula_hedge_gives_equal_dollars_at_entry(px0, py0):
    panel = make_panel(px0, py0)
    tr, te = _split(panel)
    m = CopulaMethod().fit(tr["x"], tr["y"])
    r = m.generate(tr["x"], tr["y"], te["x"], te["y"])
    x0, y0 = tr["x"].iloc[-1], tr["y"].iloc[-1]        # last training close: known at entry
    assert r.hedge * x0 == pytest.approx(y0, rel=1e-6)


def test_pca_hedge_does_not_depend_on_price_level():
    # Same returns, two price levels. Beta is a return ratio, so the hedge in price units must
    # scale with y0/x0: h*x0/y0 (the dollar ratio that equals beta) must be the same for both.
    def dollar_ratio(px0, py0):
        panel = make_panel(px0, py0)
        tr, te = _split(panel)
        r = PCAMethod().generate(tr["x"], tr["y"], te["x"], te["y"],
                                 panel_train=tr, panel_test=te)
        x0, y0 = tr["x"].iloc[-1], tr["y"].iloc[-1]
        return r.hedge * x0 / y0

    assert dollar_ratio(10.0, 5000.0) == pytest.approx(dollar_ratio(100.0, 100.0), rel=1e-6)
