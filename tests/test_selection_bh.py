"""Benjamini-Hochberg and the hypothesis tests used in selection."""

from hypothesis import given
from hypothesis import strategies as st

from jodicheck.stats.correction import benjamini_hochberg, bh_adjusted_pvalues


def test_bh_known_example():
    p = [0.001, 0.008, 0.039, 0.041, 0.2]
    # Thresholds k/5 * 0.10 = 0.02, 0.04, 0.06, 0.08, 0.10.
    # Ranks 1-4 pass (largest passing rank is 4), rank 5 (0.2) fails.
    rej = benjamini_hochberg(p, fdr=0.10)
    assert rej == [True, True, True, True, False]


@given(st.lists(st.floats(min_value=0.0, max_value=1.0), min_size=1, max_size=30))
def test_bh_adjusted_p_are_valid(ps):
    adj = bh_adjusted_pvalues(ps, fdr=0.10)
    assert len(adj) == len(ps)
    assert all(0.0 <= a <= 1.0 for a in adj)
    assert all(a >= b - 1e-12 for a, b in zip(adj, ps))  # adjusted never below raw
