"""The vectorised and event-driven engines must agree exactly."""

import numpy as np
import pytest
import yaml

from jodicheck.backtest.walkforward import backtest_pair
from jodicheck.config import DEFAULT_CONFIG_PATH
from jodicheck.costs import CostModel
from jodicheck.data.synthetic import make_cointegrated_pair

CFG = yaml.safe_load(open(DEFAULT_CONFIG_PATH))
METHODS = ["distance", "engle_granger", "kalman", "ou_bertram", "copula", "pca"]


@pytest.mark.parametrize("method", METHODS)
def test_engines_agree(method):
    df = make_cointegrated_pair(n=1260, seed=3)
    v = backtest_pair(df, "X", "Y", method, CFG, CostModel(), engine="vectorised")
    e = backtest_pair(df, "X", "Y", method, CFG, CostModel(), engine="event")
    np.testing.assert_allclose(v["returns"].values, e["returns"].values, atol=1e-12)
    assert v["n_trades"] == e["n_trades"]
