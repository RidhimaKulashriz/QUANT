"""Check the e-value alarm on synthetic spreads (label: SYNTHETIC).

- Null check: stationary AR(1) spreads with no break. The alarm rate should stay at or below alpha.
- Break check: the same spreads become random walks at day 600. Report detection rate and delay.
Writes results/tether_evalue.json and docs/charts/08_evalue_alarm.png.
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from jodicheck.tether.evalue import evalue_log_path, first_alarm, fit_ar1  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
ALPHA, TRAIN, T, BREAK, PHI, SD, N = 0.05, 250, 1000, 600, 0.9, 0.02, 1000


def simulate(rng, n, brk: bool):
    eps = rng.normal(0, SD, (n, T))
    s = np.zeros((n, T))
    for t in range(1, T):
        s[:, t] = PHI * s[:, t - 1] + eps[:, t]
    if brk:
        for t in range(BREAK, T):
            s[:, t] = s[:, t - 1] + eps[:, t]
    return s


def run(paths, true_params: bool = False, train: int = TRAIN):
    alarms, delays = [], []
    for s in paths:
        phi, sigma = (PHI, SD) if true_params else fit_ar1(s[:train])
        log_e = evalue_log_path(s, phi, sigma, start=train)
        k = first_alarm(log_e, ALPHA)
        alarms.append(k is not None)
        if k is not None:
            delays.append(train + k)
    return alarms, delays


rng = np.random.default_rng(0)
null_paths = simulate(rng, N, brk=False)
null_alarms, _ = run(null_paths)
null_true_alarms, _ = run(null_paths, true_params=True)
null_est500_alarms, _ = run(null_paths, train=500)
brk_alarms, brk_days = run(simulate(rng, N, brk=True))
null_rate = float(np.mean(null_alarms))
mc_se = float(np.sqrt(null_rate * (1 - null_rate) / N))
after_break = [d for d in brk_days if d >= BREAK]
res = {
    "label": "SYNTHETIC", "alpha": ALPHA, "train_days": TRAIN, "series_days": T, "break_day": BREAK,
    "planted": {"phi": PHI, "innovation_sd": SD}, "paths": N,
    "null_false_alarm_rate_true_params": float(np.mean(null_true_alarms)),
    "null_false_alarm_rate_estimated_250d": null_rate, "null_mc_standard_error": mc_se,
    "null_false_alarm_rate_estimated_500d": float(np.mean(null_est500_alarms)),
    "finding": ("With the true parameters the alarm holds its alpha. With parameters estimated from past data "
                "the false-alarm rate is inflated (see the estimated rates). The anytime guarantee does not "
                "hold on real data as implemented."),
    "break_detection_rate": float(np.mean(brk_alarms)),
    "break_alarm_after_break_rate": float(len(after_break) / N),
    "break_median_delay_days": float(np.median(np.array(after_break) - BREAK)) if after_break else None,
    "break_alarm_before_break_rate": float(np.mean([d < BREAK for d in brk_days])) if brk_days else 0.0,
    "note": "Parameters are estimated on the first 250 days only. Ville's bound is exact only with known parameters.",
}
(ROOT / "results" / "tether_evalue.json").write_text(json.dumps(res, indent=2))

fig, ax = plt.subplots(figsize=(8.6, 4.2))
ax.bar(["no break, estimated\nparameters (false alarms)", "break at day 600\n(detected)"],
       [res["null_false_alarm_rate_estimated_250d"] * 100, res["break_detection_rate"] * 100],
       color=["#8a8f99", "#FF4D4D"])
ax.axhline(ALPHA * 100, color="#0A1128", ls="--", lw=1)
ax.text(1.42, ALPHA * 100 + 2, "alpha = 5%", fontsize=9, ha="right")
ax.set_ylabel("Share of simulated spreads (%)")
ax.set_title("E-value break alarm, SYNTHETIC: false alarms exceed alpha with estimated parameters", loc="left", fontweight="bold")
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig(ROOT / "docs" / "charts" / "08_evalue_alarm.png", dpi=140)
print(json.dumps({k: v for k, v in res.items() if k != "note"}, indent=1))
