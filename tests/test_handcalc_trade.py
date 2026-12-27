"""One hand-calculated trade, with costs, must match both engines to 1e-12.

Setup (all prices are made up):
* x is always 100. y is 100 until day 4, then 101 from day 5 on.
* hedge = 1, so the weights are wy = y/(y+x) and wx = x/(y+x).
* The spread z is given directly (spread_is_z), so the rule is easy to follow:
    z = [0, 0, 0, -2.5, -2.5, -0.5, 0, 0, ...]
  Signal at close 3 (z=-2.5) -> go long the spread. Trade executes at close 4.
  Signal at close 6 (z=0)    -> exit. Trade executes at close 7.
Hand arithmetic:
  Only day 5 has a price move that is earned: held[4]=+1 earns
  wy[4]*ry[5] = 0.5 * 0.01 = 0.005.
  Costs: entry at close 4 uses weights (0.5, 0.5); exit at close 7 uses
  weights (101/201, 100/201). Each leg cost is written out below from the rates.
"""

import numpy as np
import pandas as pd
import pytest
import yaml

from jodicheck.backtest.engine import run_event, run_vectorised
from jodicheck.config import DEFAULT_CONFIG_PATH
from jodicheck.costs import CostModel


def _leg(notional, is_buy, c):
    brokerage = notional * c["brokerage_pct"]
    exchange = notional * c["exchange_pct"]
    gst = (brokerage + exchange) * c["gst_pct"]
    slippage = notional * c["slippage_pct"]
    stamp = notional * c["stamp_duty_pct"] if is_buy else 0.0
    stt = 0.0 if is_buy else notional * c["stt_pct"]
    return brokerage + exchange + gst + slippage + stamp + stt


def _rebalance(wy, wx, c):
    # Buy the y leg (long spread), sell the x leg.
    return _leg(wy, True, c) + _leg(wx, False, c)


def _setup():
    idx = pd.bdate_range("2020-01-01", periods=12)
    y = pd.Series([100.0] * 5 + [101.0] * 7, index=idx)
    x = pd.Series([100.0] * 12, index=idx)
    z = pd.Series([0, 0, 0, -2.5, -2.5, -0.5, 0, 0, 0, 0, 0, 0], index=idx, dtype=float)
    hedge = pd.Series(1.0, index=idx)
    return idx, x, y, z, hedge


@pytest.mark.parametrize("runner", [run_vectorised, run_event])
def test_hand_calculated_trade_matches_with_costs(runner):
    cfg = yaml.safe_load(open(DEFAULT_CONFIG_PATH))
    # Make the time stop irrelevant and the stop far away, so only the rules above apply.
    cfg["backtest"]["time_stop_half_lives"] = 100
    idx, x, y, z, hedge = _setup()
    cost = CostModel()
    meta = {"spread_is_z": True, "entry": 2.0, "exit": 0.0, "stop": 4.0}
    out = runner(z, hedge, x, y, cfg, cost, 1.0, 10.0, meta)

    c = cfg["costs"]
    c = {k: float(v) for k, v in c.items() if k != "futures_lot_size"}
    entry_cost = _rebalance(0.5, 0.5, c)
    exit_cost = _rebalance(101 / 201, 100 / 201, c)
    expected_gross = 0.5 * 0.01
    expected_net = expected_gross - entry_cost - exit_cost

    assert out.n_trades == 1
    assert out.positions.iloc[4] == 1.0          # executed at close 4
    assert out.positions.iloc[7] == 0.0          # flat from close 7
    assert out.returns.sum() == pytest.approx(expected_net, abs=1e-12)
    assert out.total_cost == pytest.approx(entry_cost + exit_cost, abs=1e-12)
    trade = out.trades[0]
    assert trade.side == 1
    assert trade.pnl == pytest.approx(expected_net, abs=1e-12)
