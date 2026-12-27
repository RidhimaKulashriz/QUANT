"""Shared strategy types.

Every strategy turns training data into a *spread* and a hedge ratio for the
test window. The backtest engine then z-scores the spread with one shared
rolling window and applies one shared signal rule. This guarantees the two
engines (vectorised and event-driven) compare methods on identical entries.

``meta`` may carry method-specific overrides: entry, exit, stop, time_stop_hl,
z_window. The engine uses these when present, else the config defaults.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import pandas as pd


@dataclass
class StrategyResult:
    name: str
    spread: pd.Series                  # the series the engine z-scores
    hedge: pd.Series | float          # hedge ratio (time-varying or fixed)
    meta: dict[str, Any] = field(default_factory=dict)
    fit_info: dict[str, Any] = field(default_factory=dict)


class PairStrategy:
    """Interface every pair method implements."""

    name: str = "base"

    def fit(self, train_x: pd.Series, train_y: pd.Series) -> PairStrategy:
        raise NotImplementedError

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
        raise NotImplementedError
