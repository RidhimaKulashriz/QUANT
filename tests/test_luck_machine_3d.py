"""Luck Machine 3D summary page: pinned library, honest caveat, 2D fallback, recorded browser check."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "site" / "luck_machine_3d.html").read_text(encoding="utf-8")


def test_pinned_and_not_floating():
    assert "three@0.160.0" in HTML and "three@latest" not in HTML


def test_caveat_and_label_present():
    assert "REAL" in HTML and "Summary, not a distribution" in HTML
    assert "not a null distribution" in HTML


def test_2d_fallback_has_six_methods():
    assert HTML.count("<rect ") == 6


def test_takeaway_matches_results():
    rows = json.loads((ROOT / "results" / "luck_machine.json").read_text())["rows"]
    above = [r["method"] for r in rows if r["observed"] > r["null_mean"]]
    assert sorted(above) == ["distance", "ou_bertram"]
    assert "p = 0.032" in HTML and "p 0.27" in HTML


def test_recorded_browser_check_passed():
    check = json.loads((ROOT / "results" / "luck_machine_3d_check.json").read_text())
    assert check["three_ready"] is True and check["console_errors"] == []
