"""Health label rules, and the label applied to known pairs."""

import pytest
from hypothesis import given
from hypothesis import strategies as st

from jodicheck.data.synthetic import make_cointegrated_pair, make_random_walks
from jodicheck.health import health_label, label_from_points


@pytest.mark.parametrize("points,label", [(4, "Healthy"), (3, "Weakening"), (2, "Weakening"),
                                          (1, "Broken"), (0, "Broken")])
def test_points_map_to_labels(points, label):
    assert label_from_points(points) == label


@given(st.integers(min_value=0, max_value=4), st.integers(min_value=0, max_value=4))
def test_label_is_monotone_in_points(a, b):
    order = {"Broken": 0, "Weakening": 1, "Healthy": 2}
    if a <= b:
        assert order[label_from_points(a)] <= order[label_from_points(b)]


def test_cointegrated_pair_scores_well():
    df = make_cointegrated_pair(n=1000, seed=2, half_life=8.0)
    res = health_label(df["X"], df["Y"])
    assert res.points >= 3
    assert res.detail["coint_p"] < 0.05


def test_random_walk_pair_does_not_score_healthy():
    # Unrelated walks: the cointegration point should usually fail.
    fails = 0
    for seed in range(20):
        df = make_random_walks(n=1000, seed=500 + seed)
        res = health_label(df["A"], df["B"])
        if not res.points >= 4:
            fails += 1
    assert fails >= 18
