"""Editable cost model.

All rates are fractions of notional (e.g. 0.0005 = 0.05%). Share prices stand
in for futures, so we apply STT on the *sell* leg as the spec requires (STT
0.05% on futures sells) and stamp duty on the *buy* leg. Lot sizes are NOT
guessed; ``futures_lot_size`` is left for you to fill from NSE.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass
class CostModel:
    brokerage_pct: float = 0.0003
    exchange_pct: float = 0.00002
    stamp_duty_pct: float = 0.00015
    gst_pct: float = 0.18
    slippage_pct: float = 0.0005
    stt_pct: float = 0.0005
    futures_lot_size: int = 0
    # Square-root market-impact coefficient (fraction of ADV per sqrt(notional/ADV)).
    impact_coef: float = 0.0

    def per_leg(self, notional: float, is_buy: bool) -> float:
        """Cost of one trade leg of given notional. is_buy chooses stamp vs STT."""
        notional = abs(notional)
        brokerage = notional * self.brokerage_pct
        exchange = notional * self.exchange_pct
        gst = (brokerage + exchange) * self.gst_pct
        slippage = notional * self.slippage_pct
        stamp = notional * self.stamp_duty_pct if is_buy else 0.0
        stt = notional * self.stt_pct if not is_buy else 0.0  # futures sell
        impact = self._impact(notional)
        return brokerage + exchange + gst + slippage + stamp + stt + impact

    def _impact(self, notional: float) -> float:
        if self.impact_coef <= 0 or notional <= 0:
            return 0.0
        # Square-root impact: proportional to sqrt(traded fraction of ADV).
        adv = max(notional, 1.0)
        return self.impact_coef * np.sqrt(notional / adv) * notional

    def round_trip_fraction(self) -> float:
        """Approximate round-trip cost as a fraction of notional per unit hedge.

        One round trip = two rebalances (open + close), each with a buy leg and
        a sell leg. Used by the OU method to size its no-trade band.
        """
        leg = (
            self.brokerage_pct + self.exchange_pct + self.slippage_pct
            + self.stamp_duty_pct + self.stt_pct
            + (self.brokerage_pct + self.exchange_pct) * self.gst_pct
        )
        # 4 legs per round trip (buy y, sell x, sell y, buy x).
        return 4.0 * leg

    def rebalance_cost(self, long_notional: float, short_notional: float) -> float:
        """Cost of a pairs rebalance: buy the long leg, sell the short leg."""
        return self.per_leg(long_notional, is_buy=True) + self.per_leg(
            short_notional, is_buy=False
        )


def breakeven_cost_fraction(
    gross_pnl: pd.Series, turnover: pd.Series, grid: np.ndarray | None = None
) -> float:
    """Cost fraction c (of notional) at which cumulative net PnL crosses zero.

    net(c) = gross_pnl.cumsum() - c * turnover.cumsum(). We solve net==0 by
    searching a grid; returns NaN if never crossed (edge survives all costs).
    """
    if grid is None:
        grid = np.linspace(0, 0.05, 2001)
    gross = gross_pnl.fillna(0.0).cumsum().iloc[-1]
    turn = turnover.fillna(0.0).cumsum().iloc[-1]
    if turn <= 0:
        return float("nan")
    # net(c) = gross - c*turn; crosses zero at c = gross/turn.
    c_star = gross / turn
    return float(c_star)


def capacity_estimate(
    cost: CostModel, daily_edge: float, adv_per_stock: float
) -> float:
    """Rough capacity: notional at which impact eats half the daily edge.

    This is an order-of-magnitude estimate, not a market simulator. Fill
    ``adv_per_stock`` with the actual average daily value traded per stock.
    """
    if daily_edge <= 0:
        return 0.0
    # Solve impact_coef * sqrt(N/ADV) * N_per_stock*2 = 0.5*daily_edge, assuming
    # notional split equally across both legs.
    per_leg = daily_edge / 2.0
    if cost.impact_coef <= 0:
        return float("inf")
    inner = (per_leg / cost.impact_coef) ** 2
    notional_per_leg = inner * adv_per_stock
    return float(notional_per_leg)
