"""Replaceable data source interface.

The project talks to data only through :class:`DataSource`. The default live
implementation is :class:`YFinanceSource` (yfinance), but anything that
returns a daily ``pd.Series`` of adjusted closes works — a CSV reader, a
database, or a deterministic synthetic source for tests.
"""

from __future__ import annotations

import time
from typing import Protocol, runtime_checkable

import pandas as pd


@runtime_checkable
class DataSource(Protocol):
    """Any object that can return adjusted daily closes for one ticker."""

    def fetch(self, ticker: str, start: str, end: str) -> pd.Series:
        """Return a ``pd.Series`` of adjusted closes indexed by date.

        The index must be a ``pd.DatetimeIndex`` sorted ascending with no gaps
        explained by the source. Missing trading days must be left as ``NaN``
        (never silently filled here).
        """
        ...


class YFinanceSource:
    """Live source backed by yfinance. Imported lazily so the rest of the
    package works without yfinance installed (e.g. tests on synthetic data)."""

    def __init__(self, suffix: str = ".NS") -> None:
        self.suffix = suffix

    def _client(self):
        try:
            import yfinance as yf  # type: ignore
        except ImportError as exc:  # pragma: no cover - depends on env
            raise RuntimeError(
                "yfinance is not installed. Add it to requirements or use a "
                "different DataSource. Never invent prices."
            ) from exc
        return yf

    def fetch(self, ticker: str, start: str, end: str) -> pd.Series:
        yf = self._client()
        # Index symbols such as ^NSEI already have their Yahoo form; stocks get ".NS".
        if ticker.startswith("^") or ticker.endswith(self.suffix):
            sym = ticker
        else:
            sym = ticker + self.suffix
        last_exc: Exception | None = None
        for attempt in range(3):  # Yahoo rate-limits now and then; retry briefly
            try:
                df = yf.download(
                    sym, start=start, end=end, auto_adjust=True, progress=False, threads=False
                )
                if df is not None and not df.empty:
                    close = df["Close"]
                    # Newer yfinance returns a one-column frame; take the column.
                    if isinstance(close, pd.DataFrame):
                        close = close.iloc[:, 0]
                    close = close.astype(float).copy()
                    close.name = ticker
                    return close
                last_exc = ValueError(f"No data returned for {sym}")
            except Exception as exc:  # keep the last error for the log
                last_exc = exc
            time.sleep(1.5 * (attempt + 1))
        raise ValueError(f"Download failed for {sym}: {last_exc}")
