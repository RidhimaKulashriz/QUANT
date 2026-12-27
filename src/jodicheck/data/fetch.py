"""Download the configured universe, check it, and store it in DuckDB.

Run with:  python -m jodicheck.data.fetch

Every failed download is logged in the database and in data_cache/fetch_log.json.
Nothing is invented: a failed ticker is simply left out and reported.
"""

from __future__ import annotations

import json
import time
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

from ..config import load_config
from .checks import evaluate_panel, survivorship_bias_note
from .interface import DataSource, YFinanceSource
from .store import PriceStore


def universe(cfg: dict) -> dict[str, str]:
    """Return {ticker_symbol: sector} for every stock in config.yaml, plus index."""
    out: dict[str, str] = {}
    for sector, names in cfg["data"]["sectors"].items():
        for n in names:
            out[n] = sector
    return out


def fetch_all(cfg: dict, source: DataSource, end: str | None = None,
              pause: float = 0.2) -> tuple[pd.DataFrame, dict[str, str], list[tuple[str, str]]]:
    start = cfg["data"]["start"]
    end = end or (date.today() + timedelta(days=1)).isoformat()
    sector_of = universe(cfg)
    series, failures = {}, []
    tickers = list(sector_of) + [cfg["data"]["index"]["nifty50"]]
    for t in tickers:
        try:
            s = source.fetch(t, start, end)
            series[t] = s
        except Exception as exc:  # log and continue; never invent a series
            failures.append((t, str(exc)[:200]))
        time.sleep(pause)
    panel = pd.DataFrame(series)
    panel.index = pd.to_datetime(panel.index)
    panel = panel.sort_index()
    return panel, sector_of, failures


def build_and_store(cfg: dict, source: DataSource | None = None, out_dir: str = "results") -> dict:
    source = source or YFinanceSource()
    panel, sector_of, failures = fetch_all(cfg, source)
    reports = evaluate_panel(
        panel, cfg["data"]["max_missing_days_pct"], cfg["data"]["max_forward_fill_days"],
        cfg["data"]["extreme_move_pct"],
    )
    excluded = [t for t, r in reports.items() if r.excluded]
    keep = [t for t in panel.columns if t not in excluded]
    panel = panel[keep]
    store = PriceStore(cfg["data"]["cache_db"])
    checksum = store.save_panel(panel, source="yfinance")
    for t, err in failures:
        store.log_failed_download(t, err)
    store.close()
    summary = {
        "source": "yfinance (live download, adjusted closes)",
        "checksum_sha256": checksum,
        "n_tickers_requested": len(sector_of) + 1,
        "n_tickers_kept": len(keep),
        "rows": int(panel.notna().sum().sum()),
        "first_date": str(panel.index.min().date()),
        "last_date": str(panel.index.max().date()),
        "failed_downloads": failures,
        "excluded_missing_gt_limit": {t: reports[t].missing_pct for t in excluded},
        "extreme_moves_over_30pct": {
            t: reports[t].extreme.assign(date=lambda d: d["date"].astype(str)).to_dict("records")
            for t in keep if len(reports[t].extreme)
        },
        "possible_splits": {
            t: reports[t].possible_splits.assign(date=lambda d: d["date"].astype(str)).to_dict("records")
            for t in keep if len(reports[t].possible_splits)
        },
        "survivorship_bias": survivorship_bias_note(),
        "sector_of": {t: sector_of.get(t, "index") for t in keep},
    }
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    Path(out_dir, "fetch_log.json").write_text(json.dumps(summary, indent=2, default=str))
    return summary


if __name__ == "__main__":
    cfg = load_config().raw
    s = build_and_store(cfg)
    print(json.dumps({k: v for k, v in s.items() if k not in ("sector_of",)}, indent=2, default=str)[:4000])
