"""Public-safety checks for what the app shows (no Streamlit imports)."""

from __future__ import annotations

import pandas as pd

from ..safety import assert_no_future_prices


def assert_chart_safe(df: pd.DataFrame | pd.Series) -> None:
    """Raise if any date in a chart or table is newer than the cutoff."""
    idx = df.index if hasattr(df, "index") else pd.DatetimeIndex([])
    if isinstance(idx, pd.DatetimeIndex) and len(idx):
        assert_no_future_prices(idx)
