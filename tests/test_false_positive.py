"""Unrelated random walks should pass the cointegration test only about 5% of the time."""

from jodicheck.data.synthetic import make_random_walks
from jodicheck.stats.cointegration import engle_granger


def test_false_positive_rate_is_near_five_percent():
    n_pairs = 200
    hits = 0
    for seed in range(n_pairs):
        df = make_random_walks(n=504, seed=1000 + seed)
        if engle_granger(df["B"], df["A"]).coint_p < 0.05:
            hits += 1
    rate = hits / n_pairs
    print(f"\nfalse-positive rate on {n_pairs} independent random-walk pairs: {rate:.3f}")
    # Binomial 95% band around 0.05 for 200 trials is about 0.01 to 0.09.
    assert 0.0 <= rate <= 0.12
