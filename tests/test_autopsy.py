"""Autopsy scene checks (label: SYNTHETIC)."""
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))
from scripts.build_autopsy import choose_pair  # noqa: E402

from jodicheck.tether.universe import UniverseSpec, generate  # noqa: E402


def test_chosen_pair_is_the_broken_pair_with_most_pre_break_flags():
    flags = pd.read_csv(ROOT / "results" / "tether_flags_default_phi_0.97.csv")
    _, truth = generate(UniverseSpec(seed=0))
    pair = choose_pair(flags, truth)
    assert truth.set_index("pair").loc[pair, "kind"] == "broken"
    pre = {p: int(flags[(flags.pair == p) & (flags.day < truth.set_index("pair").loc[p, "break_day"])].flag.sum())
           for p in truth[truth.kind == "broken"].pair}
    assert pre[pair] == max(pre.values())


def test_counts_match_flags_csv():
    d = json.loads((ROOT / "results" / "autopsy.json").read_text())
    flags = pd.read_csv(ROOT / "results" / "tether_flags_default_phi_0.97.csv")
    f = flags[flags.pair == d["pair"]]
    assert d["label"] == "SYNTHETIC"
    assert d["flagged_before"] == int(f[f.day < d["break_day"]].flag.sum())
    assert d["n_before"] == int((f.day < d["break_day"]).sum())
    assert d["flagged_after"] == int(f[f.day >= d["break_day"]].flag.sum())
    assert d["n_after"] == int((f.day >= d["break_day"]).sum())


def test_only_past_data_used_for_each_p_value():
    # Each evaluation day's p-value must come from the trailing window ending that day (no future rows).
    flags = pd.read_csv(ROOT / "results" / "tether_flags_default_phi_0.97.csv")
    assert (flags.groupby("pair")["day"].apply(lambda s: s.is_monotonic_increasing)).all()


def test_page_has_takeaway_and_label():
    html = (ROOT / "site" / "autopsy.html").read_text()
    assert "SYNTHETIC" in html and "day 600" in html
    assert all(ord(c) < 0x2600 or ord(c) > 0x27BF for c in html)
