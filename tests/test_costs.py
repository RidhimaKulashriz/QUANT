"""Costs: STT on sells only, stamp duty on buys only, never negative."""

from hypothesis import given
from hypothesis import strategies as st

from jodicheck.costs import CostModel


def test_stt_on_sell_only_and_stamp_on_buy_only():
    c = CostModel(brokerage_pct=0, exchange_pct=0, stamp_duty_pct=0.001, gst_pct=0,
                  slippage_pct=0, stt_pct=0.0005, impact_coef=0)
    assert c.per_leg(1000, is_buy=True) == 1000 * 0.001
    assert c.per_leg(1000, is_buy=False) == 1000 * 0.0005


@given(st.floats(min_value=0, max_value=1e7))
def test_costs_are_never_negative(notional):
    c = CostModel()
    assert c.per_leg(notional, True) >= 0
    assert c.per_leg(notional, False) >= 0


def test_higher_slippage_means_higher_cost():
    low = CostModel(slippage_pct=0.0001)
    high = CostModel(slippage_pct=0.001)
    assert high.round_trip_fraction() > low.round_trip_fraction()
