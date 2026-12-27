"""Bond Fragility Score: no lookahead, label rule, and scoring formulas (SYNTHETIC data)."""
import numpy as np
import pandas as pd

from jodicheck.tether.bfs import build_rows, features
from jodicheck.tether.evaluate import brier, log_loss, reliability
from jodicheck.tether.universe import UniverseSpec, generate


def test_features_do_not_use_future_prices():
    rng = np.random.default_rng(0)
    a = np.cumsum(rng.normal(0, 0.01, 600))
    b = a + rng.normal(0, 0.02, 600)
    t = 400
    f1 = features(a, b, t)
    a2, b2 = a.copy(), b.copy()
    a2[t + 1:] = rng.normal(0, 5, len(a) - t - 1)   # overwrite the future
    b2[t + 1:] = rng.normal(0, 5, len(b) - t - 1)
    f2 = features(a2, b2, t)
    assert f1 == f2


def test_break_label_matches_planted_break_day():
    prices, truth = generate(UniverseSpec(n_days=900, n_true=2, n_fake=2, n_broken=2,
                                          break_day=500, seed=4))
    H = 126
    rows = pd.DataFrame(build_rows(prices, truth, H=H))
    assert len(rows) > 0
    for _, r in rows.iterrows():
        bd = truth.set_index("pair").loc[r.pair, "break_day"]
        expected = float(not np.isnan(bd) and r.t < bd <= r.t + H)
        assert r.y == expected


def test_brier_and_log_loss_known_values():
    assert abs(brier([0.5, 1.0], [1.0, 1.0]) - 0.125) < 1e-12
    assert abs(log_loss([0.5], [1.0]) - np.log(2)) < 1e-9


def test_ece_known_value_and_perfect_calibration():
    ece, _ = reliability([0.2] * 10, [0] * 10)
    assert abs(ece - 0.2) < 1e-12
    p = np.array([0.0, 0.0, 1.0, 1.0])
    ece0, _ = reliability(p, p)
    assert ece0 == 0.0
