"""The shared chart tools must be on every site page that has a chart, and the browser check must have passed."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"


def test_tools_script_exists_and_is_plain_js():
    js = (SITE / "chart_tools.js").read_text(encoding="utf-8")
    assert "savePng" in js and "setZoom" in js
    assert "http://" not in js.replace("http://www.w3.org/2000/svg", "")  # no network calls


def test_every_page_with_a_chart_loads_the_tools():
    for page in SITE.glob("*.html"):
        text = page.read_text(encoding="utf-8")
        if "<svg" in text and page.name != "scenes.html":
            assert 'src="chart_tools.js"' in text, page.name


def test_recorded_browser_check_passed():
    check = json.loads((ROOT / "results" / "chart_tools_check.json").read_text())
    assert check["failed"] == []
    for r in check["pages"]:
        assert r["toolbars"] == r["svg_charts"], r["page"]
        assert r["zoom_changes_view"] and r["reset_restores_view"], r["page"]
        assert r["png_bytes"] > 0 and r["errors"] == [], r["page"]
