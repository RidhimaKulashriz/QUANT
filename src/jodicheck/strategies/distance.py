"""Distance method (Gatev, Goetzmann and Rouwenhorst, 2006).

The baseline. Each price is normalised to start at 1.0; the spread is the gap
between the two normalised series. The position is sized in dollars: the hedge
is the ratio of the two last training closes, so each leg has equal notional at
entry, whatever the price levels. (An earlier version used a ratio of averages of
normalised prices, which is about 1 for any pair and left the book unhedged when
the two prices were far apart.)
"""

from __future__ import annotations

import pandas as pd

from .base import PairStrategy, StrategyResult


class DistanceMethod(PairStrategy):
    name = "distance"

    def fit(self, train_x: pd.Series, train_y: pd.Series) -> DistanceMethod:
        return self

    def generate(
        self,
        train_x: pd.Series,
        train_y: pd.Series,
        test_x: pd.Series,
        test_y: pd.Series,
        z_window: int = 30,
        cost_fraction: float = 0.0,
        **kwargs: object,
    ) -> StrategyResult:
        # Normalise each series to its own training start (start = 1.0).
        nx0, ny0 = train_x.iloc[0], train_y.iloc[0]
        test_nx = test_x / nx0
        test_ny = test_y / ny0
        spread = test_ny - test_nx
        # Hedge in price units: h shares-equivalent of x per unit of y, so that
        # h * x_last == y_last (equal dollars at the last training close).
        hedge = float(train_y.iloc[-1] / train_x.iloc[-1])
        return StrategyResult(
            name=self.name,
            spread=spread,
            hedge=hedge,
            meta={"z_window": z_window},
            fit_info={"hedge": hedge},
        )
