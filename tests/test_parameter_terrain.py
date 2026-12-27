"""Parameter Terrain checks (label: REAL, development period only)."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))
from scripts.build_parameter_terrain import grid_cells  # noqa: E402


def test_grid_is_three_by_three_from_logged_trials():
    cells = grid_cells()
    assert len(cells) == 9
    assert sorted({k[0] for k in cells}) == [1.5, 2.0, 2.5]
    assert sorted({k[1] for k in cells}) == [3.0, 4.0, 5.0]


def test_saved_json_matches_trials_and_takeaway_numbers():
    d = json.loads((ROOT / "results" / "parameter_terrain.json").read_text())
    cells = grid_cells()
    assert d["label"] == "REAL" and "not out-of-sample" in d["scope"]
    for c in d["cells"]:
        assert abs(cells[(c["entry"], c["stop"])] - c["sharpe"]) < 1e-12
    assert round(d["min"], 2) == -0.50 and round(d["max"], 2) == 0.28
    assert d["positive_cells"] == 3


def test_default_cell_present_and_page_has_no_emoji():
    cells = grid_cells()
    assert (2.0, 4.0) in cells
    html = (ROOT / "site" / "parameter_terrain.html").read_text()
    assert "Outlined: default (entry 2" in html
    assert all(ord(c) < 0x2600 or ord(c) > 0x27BF for c in html)
