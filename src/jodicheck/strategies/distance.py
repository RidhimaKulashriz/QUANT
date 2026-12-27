"""Distance method (Gatev, Goetzmann and Rouwenhorst, 2006).

The baseline. Each price is normalised to start at 1.0; the spread is the gap
between the two normalised series. The hedge ratio is 1:1 on normalised prices
(equal notional), so this method needs no cointegration test.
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
        # Hedge in original-price units = ratio of training means, so the
        # spread above is the equal-notional gap.
        hedge = float((train_y / ny0).mean() / (train_x / nx0).mean())
        return StrategyResult(
            name=self.name,
            spread=spread,
            hedge=hedge,
            meta={"z_window": z_window},
            fit_info={"hedge": hedge},
        )
