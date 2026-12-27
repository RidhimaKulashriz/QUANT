"""Local price cache in DuckDB with a content checksum.

Why DuckDB: it is a single file, fast, and lets us store the panel and its
checksum next to each other. The checksum is over the *sorted* canonical
representation so it is stable across re-saves.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import duckdb
import pandas as pd


class NoPriceData(RuntimeError):
    """The price database exists but has no prices yet (for example, a fresh clone)."""


class PriceStore:
    """Store/load a price panel and its checksum in a DuckDB file."""

    def __init__(self, db_path: str | Path) -> None:
        self.db_path = str(db_path)
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self._con = duckdb.connect(self.db_path)

    def save_panel(self, panel: pd.DataFrame, source: str = "synthetic") -> str:
        """Persist ``panel`` (dates x tickers) and return its checksum."""
        df = panel.copy()
        df.index.name = "date"
        long = df.reset_index().melt(id_vars="date", var_name="ticker", value_name="close")
        long = long.dropna(subset=["close"])
        self._con.execute("DROP TABLE IF EXISTS prices")
        self._con.execute(
            "CREATE TABLE prices AS SELECT * FROM long"
        )
        self._con.execute(
            "CREATE OR REPLACE TABLE meta AS SELECT ? AS source, ? AS checksum",
            [source, self.checksum()],
        )
        return self.checksum()

    def load_panel(self) -> pd.DataFrame:
        has_table = self._con.execute(
            "SELECT count(*) FROM information_schema.tables WHERE table_name = 'prices'"
        ).fetchone()[0]
        if not has_table:
            raise NoPriceData(
                f"No price data in {self.db_path}. The price database is git-ignored, so a fresh "
                "clone does not have it. Run:  PYTHONPATH=src python -m jodicheck.data.fetch"
            )
        df = self._con.execute(
            "SELECT date, ticker, close FROM prices ORDER BY date, ticker"
        ).df()
        if df.empty:
            return pd.DataFrame()
        out = df.pivot(index="date", columns="ticker", values="close")
        out.index = pd.to_datetime(out.index)
        return out.sort_index()

    def checksum(self) -> str:
        """SHA-256 over the canonical (date, ticker, close) byte stream."""
        rows = self._con.execute(
            "SELECT date, ticker, close FROM prices ORDER BY date, ticker"
        ).fetchall()
        h = hashlib.sha256()
        for d, t, c in rows:
            h.update(f"{d}|{t}|{float(c):.10f}\n".encode())
        return h.hexdigest()

    def log_failed_download(self, ticker: str, error: str) -> None:
        self._con.execute(
            "CREATE TABLE IF NOT EXISTS failed_downloads "
            "(ticker VARCHAR, error VARCHAR, ts TIMESTAMP DEFAULT now())"
        )
        self._con.execute(
            "INSERT INTO failed_downloads (ticker, error) VALUES (?, ?)", [ticker, error]
        )

    def failed_downloads(self) -> list[tuple[str, str]]:
        try:
            return self._con.execute(
                "SELECT ticker, error FROM failed_downloads ORDER BY ts"
            ).fetchall()
        except Exception:
            return []

    def verify(self, expected: str) -> bool:
        return self.checksum() == expected

    def close(self) -> None:
        self._con.close()
