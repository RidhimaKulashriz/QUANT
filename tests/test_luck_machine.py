"""Luck Machine scene checks (label: REAL, development period only)."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))
from scripts.build_luck_machine import p_value  # noqa: E402


def test_p_value_recomputed_matches_study_for_every_method():
    nulls = pd.read_csv(ROOT / "results" / "timing_null.csv")
    study = json.loads((ROOT / "results" / "study.json").read_text())
    for m, g in nulls.groupby("method"):
        rt = study["luck"][m]["random_timing"]
        assert abs(p_value(g["null_gross_pnl"].to_numpy(), rt["observed_gross_pnl"]) - rt["p_value"]) < 1e-9, m


def test_scene_summary_is_real_and_complete():
    d = json.loads((ROOT / "results" / "luck_machine.json").read_text())
    assert d["label"] == "REAL"
    assert "not out-of-sample" in d["scope"]
    assert [r["method"] for r in d["rows"]] == ["distance", "engle_granger", "kalman", "ou_bertram", "copula", "pca"]
    assert all(r["n"] == 5000 for r in d["rows"])


def test_nulls_are_centred_below_distance_result():
    d = {r["method"]: r for r in json.loads((ROOT / "results" / "luck_machine.json").read_text())["rows"]}
    assert d["distance"]["observed"] > d["distance"]["null_mean"]


def test_scene_page_has_six_panels_and_label():
    html = (ROOT / "site" / "luck_machine.html").read_text()
    assert html.count("monospace\">real ") == 6
    assert ">REAL<" in html and "development period only" in html.lower()
    assert all(ord(c) < 0x2600 or ord(c) > 0x27BF for c in html)
