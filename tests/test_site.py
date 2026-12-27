"""The static TETHER page: builds, loads nothing external, and labels its numbers SYNTHETIC."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.build_tether_site import main as build  # noqa: E402


def test_page_builds_and_is_self_contained(tmp_path):
    path = build(out_dir=tmp_path)
    text = path.read_text()
    assert text.startswith("<!doctype html>")
    # no network loads: no src/href pointing outside, no @import, no remote fonts
    assert not re.search(r'(src|href)\s*=\s*"https?://', text)
    assert "@import" not in text
    assert "fonts.googleapis" not in text
    # palette and labels
    for colour in ["#0A1128", "#F5F7FB", "#4C6FFF", "#FFB020", "#FF4D4D"]:
        assert colour in text
    assert "SYNTHETIC" in text
    # the verdict is stated, not hidden
    assert "No, not clearly" in text
