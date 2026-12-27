"""Data-quality checks.

We never invent or silently fill price data. These helpers *measure* problems
(missing days, possible splits, extreme moves) and decide what to exclude or
flag. Forward-filling is bounded and reported, never hidden.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd


def expected_trading_days(start: str, end: str) -> pd.DatetimeIndex:
    """Business-day calendar over the requested span (no holiday calendar)."""
    return pd.bdate_range(start, end)


def missing_days(series: pd.Series, calendar: pd.DatetimeIndex | None = None) -> tuple[list[str], float]:
    """Return (missing trading-day dates, percent of calendar missing).

    ``calendar`` should be the dates on which the market traded. A weekday
    calendar is NOT used by default: NSE holidays would look like missing data
    and would exclude almost every stock. In ``evaluate_panel`` the calendar is
    the set of dates where at least one stock in the panel has a price.
    """
    if series.empty:
        return [], 0.0
    if calendar is None:
        calendar = expected_trading_days(str(series.index.min().date()), str(series.index.max().date()))
    span = calendar[(calendar >= series.index.min()) & (calendar <= series.index.max())]
    have = set(series.dropna().index)
    missing = [d for d in span if d not in have]
    pct = 100.0 * len(missing) / max(len(span), 1)
    return [d.strftime("%Y-%m-%d") for d in missing], round(pct, 3)


def extreme_moves(series: pd.Series, pct: float = 30.0) -> pd.DataFrame:
    """Daily log-return moves beyond ``pct`` (absolute), for human checking."""
    if series.empty:
        return pd.DataFrame(columns=["date", "ret_pct"])
    ret = series.pct_change().dropna()
    mask = ret.abs() * 100.0 > pct
    out = pd.DataFrame({"date": ret.index[mask], "ret_pct": (ret[mask] * 100).round(2)})
    return out.reset_index(drop=True)


def possible_splits(series: pd.Series) -> pd.DataFrame:
    """Heuristic flag for possible splits/large jumps (ratio far from 1).

    These are NOT auto-corrected. They are flagged so a human checks whether a
    split adjustment is missing in the source data.
    """
    if series.empty:
        return pd.DataFrame(columns=["date", "ratio"])
    ratio = series / series.shift(1)
    mask = (ratio > 1.5) | (ratio < 2.0 / 3.0)
    out = pd.DataFrame({"date": ratio.index[mask], "ratio": ratio[mask].round(4)})
    return out.reset_index(drop=True)


def forward_fill_limit(
    series: pd.Series, max_days: int = 2
) -> tuple[pd.Series, int, bool]:
    """Forward-fill at most ``max_days`` consecutive NaNs.

    Larger gaps are left as NaN (never invented). Returns (filled, fill_count,
    violated) where ``violated`` means some gap exceeded the limit.
    """
    filled = series.copy()
    fill_count = 0
    violated = False
    vals = filled.values
    for i in range(1, len(vals)):
        if np.isnan(vals[i]) and not np.isnan(vals[i - 1]):
            # count the run of NaNs
            j = i
            while j < len(vals) and np.isnan(vals[j]):
                j += 1
            run = j - i
            if run <= max_days:
                vals[i:j] = vals[i - 1]
                fill_count += run
            else:
                violated = True
            i = j
    filled.values[:] = vals
    return filled, fill_count, violated


@dataclass
class DataQualityReport:
    ticker: str
    n_days: int
    missing_pct: float
    missing_dates: list[str] = field(default_factory=list)
    extreme: pd.DataFrame = field(default_factory=pd.DataFrame)
    possible_splits: pd.DataFrame = field(default_factory=pd.DataFrame)
    fill_count: int = 0
    fill_violated: bool = False
    excluded: bool = False
    note: str = ""


def evaluate_panel(
    panel: pd.DataFrame,
    max_missing_pct: float = 2.0,
    max_forward_fill: int = 2,
    extreme_pct: float = 30.0,
) -> dict[str, DataQualityReport]:
    """Run all checks on every column of ``panel`` and decide exclusions."""
    out: dict[str, DataQualityReport] = {}
    # Market calendar = days on which any stock in the panel traded.
    calendar = panel.dropna(how="all").index
    for ticker in panel.columns:
        s = panel[ticker].astype(float)
        miss_dates, miss_pct = missing_days(s, calendar)
        filled, fc, viol = forward_fill_limit(s, max_forward_fill)
        panel[ticker] = filled  # bounded fill only; large gaps stay NaN
        rpt = DataQualityReport(
            ticker=ticker,
            n_days=int(s.notna().sum()),
            missing_pct=miss_pct,
            missing_dates=miss_dates,
            extreme=extreme_moves(s, extreme_pct),
            possible_splits=possible_splits(s),
            fill_count=fc,
            fill_violated=viol,
            excluded=miss_pct > max_missing_pct,
        )
        if rpt.excluded:
            rpt.note = f"Excluded: missing {miss_pct:.2f}% > {max_missing_pct:.2f}%."
        elif rpt.fill_violated:
            rpt.note = "Gaps larger than forward-fill limit left as NaN."
        out[ticker] = rpt
    return out


def survivorship_bias_note() -> str:
    """Standard disclaimer about the bias created by using today's stock list."""
    return (
        "We use the list of stocks that are liquid TODAY. Stocks that were "
        "delisted, merged, or became illiquid since 2015 are missing. This "
        "survivorship bias makes past pairs look more stable than they were, "
        "so real results are likely weaker than backtests suggest."
    )
