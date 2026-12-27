"""Recovery of known parameters, and cointegration detection on made-up data."""

import numpy as np
import pandas as pd

from jodicheck.data.synthetic import make_cointegrated_pair, make_random_walks
from jodicheck.stats.cointegration import engle_granger
from jodicheck.stats.halflife import fit_ou, half_life_ols


def _ar1(phi, n, seed):
    rng = np.random.default_rng(seed)
    e = np.zeros(n)
    for t in range(1, n):
        e[t] = phi * e[t - 1] + rng.normal()
    return pd.Series(e, index=pd.bdate_range("2018-01-01", periods=n))


def test_known_half_life_is_recovered():
    true_hl = 15.0
    phi = 0.5 ** (1 / true_hl)
    s = _ar1(phi, 20000, seed=1)
    est = half_life_ols(s)
    assert abs(est - true_hl) / true_hl < 0.08


def test_ou_mle_recovers_phi():
    phi = 0.5 ** (1 / 10.0)
    s = _ar1(phi, 20000, seed=2)
    fit = fit_ou(s)
    assert abs(fit["phi"] - phi) < 0.02


def test_made_up_cointegrated_pair_is_found_and_beta_recovered():
    df = make_cointegrated_pair(n=1000, seed=4, beta=1.5, half_life=10.0)
    eg = engle_granger(df["Y"], df["X"])
    assert eg.coint_p < 0.05
    assert abs(eg.hedge_ratio - 1.5) < 0.1


def test_detection_rate_on_cointegrated_pairs_is_high():
    hits = 0
    for seed in range(30):
        df = make_cointegrated_pair(n=756, seed=100 + seed, beta=1.2, half_life=8.0)
        if engle_granger(df["Y"], df["X"]).coint_p < 0.05:
            hits += 1
    assert hits / 30 >= 0.8
