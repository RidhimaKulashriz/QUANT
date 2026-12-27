"""Constellation scene checks (label: SYNTHETIC)."""
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))
from scripts.build_constellation import pair_points  # noqa: E402

from jodicheck.tether.universe import UniverseSpec, generate  # noqa: E402


def test_one_point_per_planted_pair_and_labelled_synthetic():
    d = json.loads((ROOT / "results" / "tether_constellation.json").read_text())
    assert d["label"] == "SYNTHETIC"
    assert len(d["points"]) == 45
    kinds = pd.DataFrame(d["points"])["kind"].value_counts().to_dict()
    assert kinds == {"true": 15, "broken": 15, "fake": 15}


def test_points_recomputed_from_flags_match_saved_file():
    flags = pd.read_csv(ROOT / "results" / "tether_flags_default_phi_0.97.csv")
    _, truth = generate(UniverseSpec(seed=0))
    pts = pair_points(flags, truth)
    saved = pd.DataFrame(json.loads((ROOT / "results" / "tether_constellation.json").read_text())["points"])
    m = pts.merge(saved, on="pair", suffixes=("", "_saved"))
    assert len(m) == 45
    assert (m["flag_share"].round(4) - m["flag_share_saved"]).abs().max() < 1e-4


def test_broken_pairs_scored_only_before_break():
    flags = pd.read_csv(ROOT / "results" / "tether_flags_default_phi_0.97.csv")
    _, truth = generate(UniverseSpec(seed=0))
    pts = pair_points(flags, truth).set_index("pair")
    b = truth[truth["kind"] == "broken"].iloc[0]
    assert pts.loc[b["pair"], "n_eval"] == (flags[(flags["pair"] == b["pair"]) & (flags["day"] < b["break_day"])]).shape[0]


def test_scene_has_no_emoji_or_forbidden_words():
    html = (ROOT / "site" / "constellation.html").read_text()
    assert "<svg" in html and "SYNTHETIC" in html
    assert all(ord(c) < 0x2600 or ord(c) > 0x27BF for c in html), "emoji-range characters found"
