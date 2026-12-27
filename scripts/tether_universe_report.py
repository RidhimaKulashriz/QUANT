"""Run the synthetic universe through the plain cointegration detector.

Label: SYNTHETIC. Two planted settings are reported side by side, both fixed in advance:
 - default: spread_phi 0.97 (half-life about 23 days)
 - faster:  spread_phi 0.90 (half-life about 7 days)
Writes results/tether_universe.json and docs/charts/06_universe_detection.png.
"""
from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from jodicheck.tether.detect import flags_over_time, score  # noqa: E402
from jodicheck.tether.universe import UniverseSpec, generate  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SETTINGS = {
    "default_phi_0.97": UniverseSpec(seed=0),
    "faster_phi_0.90": UniverseSpec(seed=0, spread_phi=0.90),
}

out = {"label": "SYNTHETIC", "detector": "Engle-Granger on trailing 250 days, evaluated every 20 days, alpha 0.05",
       "caveat": ("median_detection_delay_days is not informative: the detector flags most broken pairs only "
                  "weakly before the break, so the first unflagged day is close to the break by construction. "
                  "Read it together with flag_rate_before_break."),
       "settings": {}}
for name, spec in SETTINGS.items():
    prices, truth = generate(spec)
    flags = flags_over_time(prices, truth)
    out["settings"][name] = {"spec": asdict(spec), "score": score(flags, truth)}
    flags.to_csv(ROOT / "results" / f"tether_flags_{name}.csv", index=False)

(ROOT / "results" / "tether_universe.json").write_text(json.dumps(out, indent=2))

fig, ax = plt.subplots(figsize=(8.6, 4.2))
labels, vals = [], []
for name, res in out["settings"].items():
    s = res["score"]
    labels += [f"{name}\ntrue: flagged", f"{name}\nfake: false alarms", f"{name}\nbroken: flagged before break"]
    vals += [s["true"]["flag_rate"], s["fake"]["false_detection_rate"], s["broken"]["flag_rate_before_break"]]
cols = ["#4C6FFF", "#FF4D4D", "#FFB020"] * len(out["settings"])
ax.bar(range(len(vals)), [v * 100 for v in vals], color=cols)
ax.set_xticks(range(len(vals)), labels, fontsize=7)
ax.set_ylabel("Share of evaluation days (%)")
ax.set_title("SYNTHETIC universe with known answers: what the plain test finds", loc="left", fontweight="bold")
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig(ROOT / "docs" / "charts" / "06_universe_detection.png", dpi=140)
print(json.dumps(out["settings"], indent=1)[:1500])
