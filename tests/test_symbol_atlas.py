"""Symbol Atlas checks (label: REAL, development period only).

These tests read the committed JSON and HTML. The builder needs data_cache/prices.duckdb (git-ignored).
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))


def _data():
    return json.loads((ROOT / "results" / "symbol_atlas.json").read_text())


def test_universe_matches_study_rules():
    d = _data()
    assert d["label"] == "REAL" and "survivorship" in d["scope"]
    assert d["n_symbols"] == 50 == len(d["rows"])
    assert d["holdout_days_removed"] == 252
    assert set(d["excluded"]) == {"TMPV", "VEDL"}
    syms = {r["symbol"] for r in d["rows"]}
    assert "^NSEI" not in syms and "TMPV" not in syms and "VEDL" not in syms


def test_development_dates_only():
    d = _data()
    # every symbol's development series stops before the last 252 rows of the panel
    assert all(r["n_days"] <= 2958 - 252 for r in d["rows"])


def test_takeaway_numbers_match_table():
    d = _data()
    rows = d["rows"]
    lo = min(rows, key=lambda r: r["vol_ann"])
    hi = max(rows, key=lambda r: r["vol_ann"])
    worst = min(rows, key=lambda r: r["max_drawdown"])
    assert lo["symbol"] in d["takeaway"] and hi["symbol"] in d["takeaway"] and worst["symbol"] in d["takeaway"]
    assert all(r["max_drawdown"] <= 0 for r in rows)


def test_largest_moves_are_reported_not_hidden():
    d = _data()
    assert len(d["largest_one_day_moves"]) == 3
    assert max(abs(m["move"]) for m in d["largest_one_day_moves"]) > 0.4
    html = (ROOT / "site" / "symbol_atlas.html").read_text()
    assert "Checked against news reports" in html and "Not an exact match" in html


def test_page_label_and_no_emoji():
    html = (ROOT / "site" / "symbol_atlas.html").read_text()
    assert ">REAL<" in html and "Development period only" in html
    assert all(ord(c) < 0x2600 or ord(c) > 0x27BF for c in html)
