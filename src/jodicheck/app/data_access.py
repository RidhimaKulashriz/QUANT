"""Price access for the app. Every read goes through the 30-day guard.

Nothing here imports Streamlit, so the tests can call these functions directly.
"""

from __future__ import annotations

import json
from datetime import date
from functools import lru_cache
from pathlib import Path

import pandas as pd

from ..data.store import PriceStore
from ..safety import clip_to_allowed

STORE_PATH = Path("data_cache/prices.duckdb")
FETCH_LOG = Path("results/fetch_log.json")


@lru_cache(maxsize=1)
def _raw_panel() -> pd.DataFrame:
    store = PriceStore(STORE_PATH)
    panel = store.load_panel()
    store.close()
    return panel


def load_visible_panel(as_of: date | None = None) -> pd.DataFrame:
    """Prices up to the 30-day cutoff only. Anything newer is dropped, never filled."""
    panel = _raw_panel()
    if panel.empty:
        return panel
    return clip_to_allowed(panel, as_of)


def sector_members(as_of: date | None = None) -> dict[str, list[str]]:
    fetch = json.loads(FETCH_LOG.read_text())
    flagged = set(fetch.get("possible_splits", {}).keys())
    out: dict[str, list[str]] = {}
    panel_cols = set(load_visible_panel(as_of).columns)
    for t, s in fetch["sector_of"].items():
        if s == "index" or t in flagged or t not in panel_cols:
            continue
        out.setdefault(s, []).append(t)
    return {k: sorted(v) for k, v in out.items()}
