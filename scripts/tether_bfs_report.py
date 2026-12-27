"""Fit the Bond Fragility Score on synthetic data and score it against baselines.

Label: SYNTHETIC. Train on rows whose label window ends before the split; test on rows at or after
the split. Rows in the purge zone (t + H >= split) are dropped so no label overlaps the test period.
Writes results/tether_bfs.json and docs/charts/07_bfs_calibration.png.
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from jodicheck.tether.bfs import build_rows  # noqa: E402
from jodicheck.tether.evaluate import fit_predict, pair_bootstrap, summarise  # noqa: E402
from jodicheck.tether.universe import UniverseSpec, generate  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
H, SPLIT = 126, 1200
SETTINGS = {
    "default_phi_0.97": dict(spread_phi=0.97),
    "faster_phi_0.90": dict(spread_phi=0.90),
}
out = {"label": "SYNTHETIC", "horizon_days": H, "split_day": SPLIT,
       "definitions": {"break": "planted break day in (t, t+H], for pairs cointegrated at t (EG p<0.05, trailing 250d)",
                       "features": "cp, drift, hl, vol (see src/jodicheck/tether/bfs.py)"},
       "settings": {}}
for name, kw in SETTINGS.items():
    spec = UniverseSpec(n_days=2000, n_true=30, n_fake=30, n_broken=60, random_breaks=True, seed=1, **kw)
    prices, truth = generate(spec)
    rows = pd.DataFrame(build_rows(prices, truth, H=H))
    train = rows[rows.t + H < SPLIT]
    test = rows[rows.t >= SPLIT]
    preds = fit_predict(train, test)
    out["settings"][name] = {
        "spec": {"spread_phi": kw["spread_phi"], "seed": 1, "n_days": 2000},
        "data_label_check": {"true_pairs_rate": float(rows[rows.kind == "true"].y_data.mean()),
                             "fake_pairs_rate": float(rows[rows.kind == "fake"].y_data.mean()),
                             "note": "a valid break label would be near 0 for true and fake pairs"},
        "rows": {"train": int(len(train)), "test": int(len(test)), "test_positives": int(test.y.sum()),
                 "test_break_rate": float(test.y.mean()), "train_break_rate": float(train.y.mean())},
        "coefficients_standardised": preds["coef"],
        "models": {k: summarise(preds[k], test.y.values) for k in ["bfs", "pvalue", "base_rate"]},
        "bootstrap": pair_bootstrap(test, preds, reps=500, seed=0),
    }
    print(name, out["settings"][name]["rows"], {k: round(out["settings"][name]["models"][k]["brier"], 4) for k in ["bfs", "pvalue", "base_rate"]})
(ROOT / "results" / "tether_bfs.json").write_text(json.dumps(out, indent=2))
res = out["settings"]["faster_phi_0.90"]

fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 4.4))
for k, col in [("bfs", "#4C6FFF"), ("pvalue", "#FFB020"), ("base_rate", "#8a8f99")]:
    tab = pd.DataFrame(res["models"][k]["reliability"])
    a1.plot(tab.mean_p, tab.obs_rate, marker="o", color=col, label=k)
a1.plot([0, 1], [0, 1], color="#1b1f2a", lw=0.8, ls="--")
a1.set_xlabel("Predicted probability of a break within 126 days")
a1.set_ylabel("Observed break rate")
a1.set_title("Reliability, faster setting (SYNTHETIC)", loc="left", fontweight="bold")
a1.legend(frameon=False)
names = ["bfs", "pvalue", "base_rate"]
briers = [res["models"][k]["brier"] for k in names]
a2.bar(names, briers, color=["#4C6FFF", "#FFB020", "#8a8f99"])
for i, v in enumerate(briers):
    a2.text(i, v + 0.002, f"{v:.3f}", ha="center")
a2.set_ylabel("Brier score (lower is better)")
a2.set_title("Out-of-sample Brier, faster setting (SYNTHETIC)", loc="left", fontweight="bold")
for ax in (a1, a2):
    ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig(ROOT / "docs" / "charts" / "07_bfs_calibration.png", dpi=140)
print(json.dumps({k: res["models"][k]["brier"] for k in names}), res["bootstrap"])
