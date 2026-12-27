"""Checks for the Tether (3D) page: pinned library, 2D fallback, honest labels, and the recorded browser check."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "site" / "tether_3d.html").read_text(encoding="utf-8")


def test_three_is_pinned_and_not_floating():
    assert "three@0.160.0" in HTML
    assert "three@latest" not in HTML
    assert not re.search(r"three@\^|three@~|three/build/three\.module\.js\"", HTML)


def test_2d_fallback_has_all_45_pairs():
    assert HTML.count('<circle') == 45
    assert "<svg" in HTML


def test_label_and_source_are_honest():
    assert "SYNTHETIC" in HTML
    assert "results/tether_constellation.json" in HTML
    assert "REAL" not in HTML.split("<body>")[1].split("<script")[0]


def test_takeaway_matches_results():
    data = json.loads((ROOT / "results" / "tether_constellation.json").read_text())
    means = {}
    for k in ("true", "broken", "fake"):
        vals = [p["flag_share"] for p in data["points"] if p["kind"] == k]
        means[k] = sum(vals) / len(vals)
    assert f"still-linked pairs {means['true']:.3f}" in HTML
    assert f"planted breaks {means['broken']:.3f}" in HTML
    assert f"never-linked pairs {means['fake']:.3f}" in HTML


def test_recorded_browser_check_passed():
    check = json.loads((ROOT / "results" / "tether_3d_check.json").read_text())
    assert check["three_ready"] is True
    assert check["console_errors"] == []
    assert check["label"] == "SYNTHETIC"
    assert (ROOT / check["screenshot"]).exists()
