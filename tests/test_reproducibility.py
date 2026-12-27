"""Same seed, same numbers."""

import numpy as np
import yaml

from jodicheck.backtest.walkforward import backtest_pair
from jodicheck.config import DEFAULT_CONFIG_PATH
from jodicheck.costs import CostModel
from jodicheck.data.synthetic import make_dataset
from jodicheck.luck import block_bootstrap_sharpe_ci, random_timing_pvalue

CFG = yaml.safe_load(open(DEFAULT_CONFIG_PATH))


def test_synthetic_data_identical_for_same_seed():
    a = make_dataset(seed=7, n=400)
    b = make_dataset(seed=7, n=400)
    assert a.equals(b)


def test_backtest_identical_for_same_inputs():
    df = make_dataset(seed=7, n=900)
    r1 = backtest_pair(df, "LEAD", "PAIR0", "engle_granger", CFG, CostModel())
    r2 = backtest_pair(df, "LEAD", "PAIR0", "engle_granger", CFG, CostModel())
    np.testing.assert_array_equal(r1["returns"].values, r2["returns"].values)


def test_luck_tests_identical_for_same_seed():
    r = np.random.default_rng(0).normal(0.0005, 0.01, 800)
    assert block_bootstrap_sharpe_ci(r, n_paths=200, seed=3) == block_bootstrap_sharpe_ci(r, n_paths=200, seed=3)
    held = np.tile([0, 1, 1, 0], 50).astype(float)
    mv = np.random.default_rng(1).normal(0, 0.01, 200)
    a = random_timing_pvalue([(held, mv)], n_shifts=300, seed=9)
    b = random_timing_pvalue([(held, mv)], n_shifts=300, seed=9)
    assert a.keys() == b.keys()
    for k in a:
        if isinstance(a[k], np.ndarray):
            assert np.array_equal(a[k], b[k])
        else:
            assert a[k] == b[k]
