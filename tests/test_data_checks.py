"""Data checks: holidays are not missing data, bounded fill, and checksum changes."""

import numpy as np
import pandas as pd

from jodicheck.data.checks import evaluate_panel, forward_fill_limit, missing_days
from jodicheck.data.store import PriceStore


def test_holiday_is_not_counted_as_missing():
    idx = pd.to_datetime(["2024-01-01", "2024-01-03", "2024-01-04"])  # 2 Jan = market holiday
    cal = pd.DatetimeIndex(idx)
    s = pd.Series([1.0, 2.0, 3.0], index=idx)
    miss, pct = missing_days(s, cal)
    assert miss == [] and pct == 0.0


def test_forward_fill_never_exceeds_limit():
    s = pd.Series([1.0, np.nan, np.nan, np.nan, 5.0])
    filled, n, violated = forward_fill_limit(s, max_days=2)
    assert violated
    assert np.isnan(filled.iloc[3])


def test_stock_with_too_many_gaps_is_excluded():
    idx = pd.bdate_range("2020-01-01", periods=200)
    a = pd.Series(np.arange(200.0) + 100, index=idx)
    b = a.copy()
    b.iloc[:20] = np.nan                      # 10% missing
    rep = evaluate_panel(pd.DataFrame({"A": a, "B": b}))
    assert rep["B"].excluded and not rep["A"].excluded


def test_checksum_changes_when_one_price_changes(tmp_path):
    idx = pd.bdate_range("2020-01-01", periods=50)
    df = pd.DataFrame({"A": np.arange(50.0) + 1, "B": np.arange(50.0) + 2}, index=idx)
    s1 = PriceStore(tmp_path / "a.duckdb")
    c1 = s1.save_panel(df)
    s1.close()
    df2 = df.copy()
    df2.iloc[10, 0] += 0.01
    s2 = PriceStore(tmp_path / "b.duckdb")
    c2 = s2.save_panel(df2)
    s2.close()
    assert c1 != c2
