"""Engle-Granger cointegration with a fixed (OLS) hedge ratio.

The hedge ratio is estimated once on the training window and held fixed during
the test window. This is the simplest cointegration method and the natural
comparison for the Kalman version.
"""

from __future__ import annotations

import pandas as pd

from ..stats.cointegration import engle_granger
from .base import PairStrategy, StrategyResult


class EngleGrangerMethod(PairStrategy):
    name = "engle_granger"

    def fit(self, train_x: pd.Series, train_y: pd.Series) -> EngleGrangerMethod:
        self._eg = engle_granger(train_y, train_x)
        self._hedge = self._eg.hedge_ratio
        self._intercept = self._eg.intercept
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
        spread = test_y - (self._intercept + self._hedge * test_x)
        return StrategyResult(
            name=self.name,
            spread=spread,
            hedge=self._hedge,
            meta={"z_window": z_window},
            fit_info={
                "hedge": self._hedge,
                "adf_p": self._eg.adf_p,
                "eg_intercept": self._intercept,
            },
        )
