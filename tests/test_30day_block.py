"""The app must never show price data newer than 30 days."""

from datetime import date, timedelta

import numpy as np
import pandas as pd
import pytest

from jodicheck.app.data_access import load_visible_panel
from jodicheck.app.guards import assert_chart_safe
from jodicheck.safety import assert_no_future_prices, clip_to_allowed, max_allowed_date


def _panel():
    # Pinned end date: the test must not depend on the wall clock.
    idx = pd.bdate_range("2025-01-01", date(2026, 12, 27).isoformat())
    return pd.DataFrame({"A": np.arange(len(idx), dtype=float)}, index=idx)


def test_clip_drops_anything_newer_than_cutoff():
    today = date(2026, 12, 27)
    cut = max_allowed_date(today)
    out = clip_to_allowed(_panel(), today)
    assert out.index.max().date() <= cut
    assert out.index.max().date() == cut or (out.index.max().date() < cut and (cut - out.index.max().date()).days < 4)


def test_assert_raises_for_recent_data():
    today = date(2026, 12, 27)
    recent = pd.DatetimeIndex([pd.Timestamp(today - timedelta(days=5))])
    with pytest.raises(ValueError):
        assert_no_future_prices(recent, as_of=today)


def test_assert_passes_for_old_data():
    today = date(2026, 12, 27)
    old = pd.DatetimeIndex([pd.Timestamp(today - timedelta(days=31))])
    assert_no_future_prices(old, as_of=today)


def test_app_loader_never_returns_newer_than_cutoff():
    try:
        panel = load_visible_panel()
    except Exception as exc:  # no database in a clean checkout
        pytest.skip(f"no price store yet: {exc}")
    if panel.empty:
        pytest.skip("empty store")
    assert panel.index.max().date() <= max_allowed_date()
    assert_chart_safe(panel)


def test_loader_clips_at_a_fixed_date():
    try:
        panel = load_visible_panel(date(2026, 12, 27))
    except Exception as exc:
        pytest.skip(f"no price store yet: {exc}")
    if panel.empty:
        pytest.skip("empty store")
    assert panel.index.max() <= pd.Timestamp("2026-11-27")
