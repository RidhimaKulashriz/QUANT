"""Changing future prices must not change any past signal or return."""

import numpy as np
import pandas as pd
import pytest
import yaml

from jodicheck.backtest.engine import rolling_z
from jodicheck.backtest.walkforward import Window, run_pair_window
from jodicheck.config import DEFAULT_CONFIG_PATH
from jodicheck.costs import CostModel
from jodicheck.data.synthetic import make_cointegrated_pair
from jodicheck.stats.hmm import HMMRegimeFilter

CFG = yaml.safe_load(open(DEFAULT_CONFIG_PATH))


def _window(df):
    idx = df.index
    return Window(idx[0], idx[503], idx[504], idx[629])


@pytest.mark.parametrize("method", ["distance", "engle_granger", "kalman", "ou_bertram", "copula", "pca"])
@pytest.mark.parametrize("engine", ["vectorised", "event"])
def test_future_prices_do_not_change_past_returns(method, engine):
    df = make_cointegrated_pair(n=700, seed=11)
    w = _window(df)
    base = run_pair_window(df, "X", "Y", method, CFG, CostModel(), w, engine)
    # Perturb every price AFTER the cut day (test day 60) and re-run.
    cut = 504 + 60                    # absolute row of the cut day
    local_cut = cut - 504             # the same day, counted inside the test window
    changed = df.copy()
    rng = np.random.default_rng(5)
    changed.iloc[cut + 1:, :] = changed.iloc[cut + 1:, :].values * (1 + rng.normal(0, 0.2, size=(len(df) - cut - 1, 2)))
    alt = run_pair_window(changed, "X", "Y", method, CFG, CostModel(), w, engine)
    a = base["outcome"]
    b = alt["outcome"]
    # Everything up to and including the cut day must be identical.
    # Window-local series start at test day 0, so the cut day is row local_cut.
    np.testing.assert_allclose(a.returns.iloc[: local_cut + 1].values, b.returns.iloc[: local_cut + 1].values, atol=1e-12)
    np.testing.assert_allclose(a.positions.iloc[: local_cut + 1].values, b.positions.iloc[: local_cut + 1].values, atol=1e-12)
    # Sanity check: the change really did alter later returns, so the test is not vacuous.
    assert not np.allclose(a.returns.values, b.returns.values)


def test_zscore_uses_only_past_and_current_values():
    s = pd.Series(np.random.default_rng(0).normal(size=300),
                  index=pd.bdate_range("2020-01-01", periods=300))
    z = rolling_z(s, 30, False)
    s2 = s.copy()
    s2.iloc[200:] += 50.0            # change only future values
    z2 = rolling_z(s2, 30, False)
    np.testing.assert_allclose(z.iloc[:200].values, z2.iloc[:200].values, equal_nan=True)


def test_hmm_filtered_probability_ignores_future_observations():
    rng = np.random.default_rng(3)
    x = np.concatenate([rng.normal(0, 1, 300), rng.normal(0, 4, 300)])
    hmm = HMMRegimeFilter(n_states=2, n_iter=20, seed=0).fit(x)
    p_full = hmm.filtered_probabilities(x)
    x2 = x.copy()
    x2[400:] = rng.normal(10, 1, 200)   # change only the future
    p_alt = hmm.filtered_probabilities(x2)
    np.testing.assert_allclose(p_full[:400], p_alt[:400], atol=1e-10)
    assert not np.allclose(p_full[400:], p_alt[400:])
