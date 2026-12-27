"""Public-safety controls.

Three hard rules live here so they cannot be quietly bypassed elsewhere:

1. The app must never show price data newer than ``DATA_CUTOFF_DAYS`` days
   old. ``max_allowed_date`` and ``assert_no_future_prices`` enforce that.
2. The app must never give buy/sell/long/short advice or predictions. The
   banned-word checker guards the user-facing strings.
3. A clear "education only" disclaimer is required on every page.
"""

from __future__ import annotations

from collections.abc import Iterable
from datetime import date, timedelta

import pandas as pd

from ._metadata import DATA_CUTOFF_DAYS

DISCLAIMER = "Education only. Not investment advice."

# Words that must never appear in app copy that could read as a directive or
# a prediction. Kept lowercase; matching is case-insensitive on whole words.
_BANNED_WORDS = (
    "buy",
    "sell",
    "long",
    "short",
    "target price",
    "will rise",
    "will fall",
    "guaranteed",
    "recommend",
    "should trade",
)


def max_allowed_date(today: date | None = None) -> date:
    """Latest date the app is allowed to display.

    Default cutoff is ``DATA_CUTOFF_DAYS`` calendar days before today. The
    backtest pipeline may use newer data, but the *public app* may not.
    """
    today = today or date.today()
    return today - timedelta(days=DATA_CUTOFF_DAYS)


def assert_no_future_prices(
    index: pd.DatetimeIndex | Iterable[object], as_of: date | None = None
) -> date:
    """Raise if any date in ``index`` is newer than the allowed cutoff.

    Returns the allowed date so callers can pin it. This is a hard guard used
    by every app page before it renders a chart or a table.
    """
    allowed = max_allowed_date(as_of)
    if isinstance(index, pd.DatetimeIndex):
        dates = index.date if hasattr(index, "date") else pd.Index(
            [d.date() for d in index]
        )
        newest = max(dates)
    else:
        newest = max(pd.Timestamp(d).date() for d in index)
    if newest > allowed:
        raise ValueError(
            f"Data includes {newest.isoformat()}, which is newer than the "
            f"allowed cutoff {allowed.isoformat()} (public-safety rule)."
        )
    return allowed


def clip_to_allowed(df: pd.DataFrame, as_of: date | None = None) -> pd.DataFrame:
    """Return only rows on or before the allowed cutoff.

    Never forward-fills or invents data; it simply drops anything too new.
    """
    allowed = max_allowed_date(as_of)
    cut = pd.Timestamp(allowed)
    mask = df.index <= cut
    return df.loc[mask]


def check_app_text(text: str) -> list[str]:
    """Return any banned advice/prediction words found in ``text``."""
    lowered = f" {text.lower()} "
    found: list[str] = []
    for word in _BANNED_WORDS:
        # whole-word, case-insensitive
        if f" {word} " in lowered or f" {word}." in lowered or f" {word}," in lowered:
            found.append(word)
    return found


def guard_app_text(text: str) -> str:
    """Assert app text has no banned words; return it unchanged if clean."""
    bad = check_app_text(text)
    if bad:
        raise ValueError(f"App copy contains banned advice words: {bad}")
    return text
