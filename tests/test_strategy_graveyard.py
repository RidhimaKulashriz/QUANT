"""Strategy Graveyard checks (label: REAL, development period only)."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))
from scripts.build_strategy_graveyard import load_trials  # noqa: E402


def test_every_logged_trial_is_on_the_page_once():
    logged = [json.loads(line) for line in (ROOT / "results" / "trials.jsonl").read_text().splitlines() if line.strip()]
    rows = load_trials()
    assert len(rows) == len(logged) == 15
    assert sorted(round(r["sharpe"], 9) for r in rows) == sorted(round(r["sharpe"], 9) for r in logged)


def test_sorted_and_counts_consistent():
    rows = load_trials()
    sh = [r["sharpe"] for r in rows]
    assert sh == sorted(sh, reverse=True)
    d = json.loads((ROOT / "results" / "strategy_graveyard.json").read_text())
    assert d["label"] == "REAL" and "not out-of-sample" in d["scope"]
    assert d["n_alive"] == sum(r["sharpe"] > 0 for r in rows) == 5
    assert d["n_buried"] == 10


def test_engle_granger_grid_range_matches_takeaway():
    d = json.loads((ROOT / "results" / "strategy_graveyard.json").read_text())
    grid = [r["sharpe"] for r in d["rows"] if r["stage"].startswith("grid")]
    assert len(grid) == 9
    assert round(min(grid), 2) == -0.50 and round(max(grid), 2) == 0.28


def test_page_has_takeaway_and_no_emoji():
    html = (ROOT / "site" / "strategy_graveyard.html").read_text()
    assert "10 of 15 trials" in html
    assert all(ord(c) < 0x2600 or ord(c) > 0x27BF for c in html)


def test_known_duplicate_setting_is_disclosed_on_page():
    rows = load_trials()
    keys = [(r["method"] if not r["stage"].startswith("grid") else "engle_granger", r["entry"], r["stop"]) for r in rows]
    dups = {k for k in keys if keys.count(k) > 1}
    assert dups == {("engle_granger", 2.0, 4.0)}
    assert "logged twice" in (ROOT / "site" / "strategy_graveyard.html").read_text()


def test_hub_links_only_to_pages_that_exist():
    import re
    hub = (ROOT / "site" / "scenes.html").read_text()
    links = re.findall(r'href="([^"]+\.html)"', hub)
    assert len(links) == 11  # every scene page in the index (rebuilt on main)
    for href in links:
        assert (ROOT / "site" / href).exists(), href
