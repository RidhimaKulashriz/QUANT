"""Tests for the synthetic universe and its scorer (SYNTHETIC data only)."""
import numpy as np
import pandas as pd
import pytest

from jodicheck.tether.detect import score
from jodicheck.tether.universe import UniverseSpec, generate


def _ar1_phi(x: np.ndarray) -> float:
    x = x - x.mean()
    return float(np.dot(x[:-1], x[1:]) / np.dot(x[:-1], x[:-1]))


def test_same_seed_gives_identical_universe():
    p1, t1 = generate(UniverseSpec(seed=7, n_days=200))
    p2, t2 = generate(UniverseSpec(seed=7, n_days=200))
    pd.testing.assert_frame_equal(p1, p2)
    pd.testing.assert_frame_equal(t1, t2)


def test_truth_counts_and_labels_match_spec():
    spec = UniverseSpec(n_days=300, n_true=4, n_fake=3, n_broken=5, break_day=200)
    prices, truth = generate(spec)
    assert truth.kind.value_counts().to_dict() == {"true": 4, "fake": 3, "broken": 5}
    assert set(truth.loc[truth.kind == "broken", "break_day"]) == {200}
    assert truth.loc[truth.kind != "broken", "break_day"].isna().all()
    assert prices.shape == (300, 2 * 12)
    assert (prices > 0).all().all()


def test_recovers_planted_spread_persistence():
    # Parameter recovery: the AR(1) coefficient of the planted spread is recovered
    # from the residual of the true pair (long sample, planted phi = 0.9).
    spec = UniverseSpec(n_days=20000, n_true=1, n_fake=0, n_broken=0, spread_phi=0.9, spread_sd=0.02, seed=3)
    prices, _ = generate(spec)
    a = np.log(prices["true_00_A"].values)
    b = np.log(prices["true_00_B"].values)
    # The planted spread is b - 0.5 - beta*a with beta known: recover it exactly from the construction.
    spread = b - 0.5 - spec.beta * a
    assert abs(_ar1_phi(spread) - 0.9) < 0.02


def test_broken_pair_spread_is_unit_root_after_break():
    spec = UniverseSpec(n_days=4000, n_true=0, n_fake=0, n_broken=1, break_day=2000, spread_phi=0.9, seed=5)
    prices, _ = generate(spec)
    a = np.log(prices["broken_00_A"].values)
    b = np.log(prices["broken_00_B"].values)
    spread = b - 0.5 - spec.beta * a
    before = _ar1_phi(spread[:2000])
    after = _ar1_phi(spread[2000:])
    assert before < 0.95      # stationary before the break
    assert after > 0.97       # close to a random walk after the break


def test_fake_pairs_are_uncorrelated():
    spec = UniverseSpec(n_days=5000, n_true=0, n_fake=1, n_broken=0, seed=9)
    prices, _ = generate(spec)
    r_a = np.diff(np.log(prices["fake_00_A"].values))
    r_b = np.diff(np.log(prices["fake_00_B"].values))
    assert abs(np.corrcoef(r_a, r_b)[0, 1]) < 0.05


def test_scorer_known_answer_on_hand_built_flags():
    truth = pd.DataFrame([
        {"pair": "t", "kind": "true", "break_day": None, "beta": 1.0},
        {"pair": "f", "kind": "fake", "break_day": None, "beta": None},
        {"pair": "b", "kind": "broken", "break_day": 100, "beta": 1.0},
    ])
    rows = []
    for day in [0, 50, 120, 150]:
        rows.append({"pair": "t", "kind": "true", "day": day, "flag": True, "p": 0.01})
        rows.append({"pair": "f", "kind": "fake", "day": day, "flag": day == 0, "p": 0.5})
    # broken: flagged before 100, cleared at day 120 and stays cleared
    for day, flag in [(50, True), (120, False), (150, False)]:
        rows.append({"pair": "b", "kind": "broken", "day": day, "flag": flag, "p": 0.3})
    s = score(pd.DataFrame(rows), truth, horizon_after_break=100)
    assert s["true"]["flag_rate"] == 1.0
    assert s["fake"]["false_detection_rate"] == 0.25
    assert s["broken"]["flag_rate_before_break"] == 1.0
    assert s["broken"]["missed_breaks"] == 0
    assert s["broken"]["median_detection_delay_days"] == 20.0
