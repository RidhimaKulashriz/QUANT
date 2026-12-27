"""Break-even cost: a trade with a known edge must cross zero where expected."""

import numpy as np
import pandas as pd

from jodicheck.costs import breakeven_cost_fraction


def test_breakeven_matches_gross_over_turnover():
    gross = pd.Series([0.0, 0.01, 0.0, 0.0])
    turnover = pd.Series([0.0, 1.0, 0.0, 1.0])
    be = breakeven_cost_fraction(gross, turnover)
    # net(c) = 0.01 - c * 2 = 0  ->  c = 0.005
    assert abs(be - 0.005) < 1e-3
