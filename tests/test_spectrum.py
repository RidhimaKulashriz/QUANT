"""Spectrum scene: every number is recomputed from the saved results."""
import json
from collections import Counter
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def _spec():
    return json.loads((ROOT / "results" / "spectrum.json").read_text())


def test_pair_count_matches_study_window_log():
    study = json.loads((ROOT / "results" / "study.json").read_text())
    windows = study["dev_selected_pairs_per_window"]["distance"]
    n = sum(len(w["pairs"]) for w in windows)
    assert _spec()["view2_spectrum_of_spreads"]["n"] == n == 23


def test_every_accepted_pair_is_within_one_sector():
    cfg = yaml.safe_load((ROOT / "config.yaml").read_text())
    sector_of = {t: s for s, ms in cfg["data"]["sectors"].items() for t in ms}
    for p in _spec()["pairs"]:
        assert sector_of[p["x"]] == sector_of[p["y"]] == p["sector"]


def test_sector_counts_match_pairs():
    spec = _spec()
    counts = Counter(p["sector"] for p in spec["pairs"])
    for row in spec["view3_sector_spectrum"]:
        assert row["pair_windows"] == counts.get(row["sector"], 0)


def test_half_life_summary_matches_pairs():
    import statistics
    spec = _spec()["view2_spectrum_of_spreads"]
    hls = [p["half_life"] for p in _spec()["pairs"]]
    assert spec["min"] == min(hls) and spec["max"] == max(hls)
    assert abs(spec["median"] - statistics.median(hls)) < 1e-9


def test_engle_granger_range_matches_trials():
    eg = [t["sharpe"] for t in _spec()["view1_spread_of_luck"]["trials"] if t["method"] == "engle_granger"]
    assert _spec()["view1_spread_of_luck"]["engle_granger_range"] == [min(eg), max(eg)]


def test_page_is_real_labelled_and_has_no_assistant_name():
    page = (ROOT / "site" / "spectrum.html").read_text().lower()
    assert "real" in page and "development period" in page
    for word in ("assistant", "claude", "anthropic", "openai"):
        assert word not in page


def test_spectral_view_matches_saved_rows_and_control_size():
    sv = json.loads((ROOT / "results" / "spectral_view.json").read_text())
    acc = sv["accepted_rows"]
    assert sv["accepted"]["n"] == len(acc) == 23
    assert sv["control"]["n"] == len(sv["control_rows"]) == 5 * len(acc)
    for r in acc[:5]:
        total = r["2-10d"] + r["10-40d"] + r["40-126d"]
        assert abs(total - 1.0) < 1e-6  # bands cover every period once the lowest bin is included


def test_spectral_difference_interval_is_reported_and_contains_estimate():
    sv = json.loads((ROOT / "results" / "spectral_view.json").read_text())
    dif = sv["slow_band_difference_accepted_minus_control"]
    lo, hi = dif["ci95_bootstrap"]
    assert lo <= dif["estimate"] <= hi
