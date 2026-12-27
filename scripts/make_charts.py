"""Draw the README charts from saved result files only. Nothing is recomputed here."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
OUT = ROOT / "docs" / "charts"
OUT.mkdir(parents=True, exist_ok=True)

NAMES = {"distance": "Distance\n(baseline)", "engle_granger": "Engle-\nGranger", "kalman": "Kalman\nhedge",
         "ou_bertram": "OU bands", "copula": "Copula", "pca": "PCA"}
INK, PAPER, GREY, RED, BLUE = "#1b1f2a", "#fbfaf7", "#8a8f99", "#c0392b", "#2d5fa8"
plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False,
                     "figure.facecolor": "white", "axes.edgecolor": INK, "text.color": INK,
                     "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK})


def save(fig, name):
    fig.tight_layout()
    fig.savefig(OUT / name, dpi=140)
    plt.close(fig)


study = json.loads((RES / "study.json").read_text())
health = json.loads((RES / "health_test.json").read_text())

# 1. Does the result survive trading costs?
sweep = study["cost_sweep"]
fig, ax = plt.subplots(figsize=(8, 4.6))
for m, v in sweep.items():
    xs = [0, 1, 2, 3]
    ys = [v[str(float(x))] * 100 for x in xs]
    ax.plot(xs, ys, marker="o", lw=2.6 if m == "distance" else 1.4,
            color=BLUE if m == "distance" else GREY, alpha=1 if m == "distance" else 0.8)
    ax.annotate(NAMES[m].replace("\n", " "), (3, ys[-1]), xytext=(6, 0), textcoords="offset points",
                va="center", fontsize=9, color=BLUE if m == "distance" else INK)
ax.axhline(0, color=INK, lw=0.8)
ax.set_xlabel("Trading cost, as a multiple of the default cost")
ax.set_ylabel("Total return over the development period (%)")
ax.set_title("Development period: total return as costs rise", loc="left", fontweight="bold")
ax.set_xticks([0, 1, 2, 3], ["0x (no costs)", "1x (default)", "2x", "3x"])
save(fig, "01_cost_sweep.png")

# 2. Sharpe ratio per method, with the luck-adjusted probability
dev = study["dev_summary"]
luck = study["luck"]
ms = list(dev)
sh = [dev[m]["sharpe"] for m in ms]
fig, ax = plt.subplots(figsize=(8, 4.6))
cols = [BLUE if m == "distance" else GREY for m in ms]
bars = ax.bar([NAMES[m] for m in ms], sh, color=cols)
for b, m in zip(bars, ms, strict=True):
    d = luck[m]["deflated_sharpe"]["dsr_probability"]
    h = b.get_height()
    if h >= 0:
        ax.text(b.get_x() + b.get_width() / 2, h + 0.03, f"{h:.2f}\nDSR {d:.2f}", ha="center", va="bottom", fontsize=9)
    else:
        ax.text(b.get_x() + b.get_width() / 2, h - 0.03, f"{h:.2f}\nDSR {d:.2f}", ha="center", va="top", fontsize=9)
ax.axhline(0, color=INK, lw=0.8)
ax.set_ylabel("Annualised Sharpe ratio (development)")
ax.set_ylim(-0.95, 1.2)
ax.set_title("Development period: Sharpe ratio and deflated Sharpe (DSR)", loc="left", fontweight="bold")
save(fig, "02_sharpe_by_method.png")

# 3. Could the timing alone explain the result? Random-timing null.
tn = pd.read_csv(RES / "timing_null.csv")
fig, axes = plt.subplots(2, 3, figsize=(10, 5.6), sharex=False)
for ax, m in zip(axes.ravel(), ms, strict=False):
    vals = tn.loc[tn.method == m, "null_gross_pnl"].values
    obs = luck[m]["random_timing"]["observed_gross_pnl"]
    p = luck[m]["random_timing"]["p_value"]
    ax.hist(vals, bins=40, color=GREY, alpha=0.7)
    ax.axvline(obs, color=BLUE if m == "distance" else RED, lw=2)
    ax.set_title(f"{NAMES[m].replace(chr(10), ' ')}  (p = {p:.3f})", fontsize=10, loc="left")
    ax.set_yticks([])
fig.supxlabel("Gross P&L. Grey: random timing shifts. Coloured line: the real strategy.", fontsize=9)
fig.suptitle("Random-timing test: is the real timing better than shifted timing?", x=0.02, ha="left",
             fontweight="bold")
save(fig, "03_random_timing_null.png")

# 4. Health label check and warning check (the honest negative result)
sr = health["stay_rate_by_label"]
w = health["warning"]["lift_vs_base_rate"]
fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 4.4))
labels = list(sr)
rates = [sr[k]["rate"] * 100 for k in labels]
a1.bar(labels, rates, color=[GREY, GREY, GREY])
for i, k in enumerate(labels):
    a1.text(i, rates[i] + 0.2, f"{rates[i]:.1f}%\nn={sr[k]['n']}", ha="center", fontsize=9)
a1.set_ylim(0, 14)
a1.set_ylabel("Share of pairs still cointegrated 126 days later (%)")
a1.set_title("Does the 'Healthy' label predict survival?", loc="left", fontsize=10, fontweight="bold")
a2.bar(["Base rate\n(all pairs)", "Precision when\nwarned"],
       [w["base_rate"] * 100, w["precision"] * 100], color=[GREY, RED])
for i, v in enumerate([w["base_rate"], w["precision"]]):
    a2.text(i, v * 100 + 1, f"{v * 100:.1f}%", ha="center")
a2.set_ylim(0, 105)
a2.set_ylabel("Share of pairs that break (%)")
a2.set_title(f"Warning flag: lift = {w['lift']:.3f}, no skill", loc="left", fontsize=10, fontweight="bold")
save(fig, "04_health_negative_result.png")

# 5. Equity curves for the development period
rets = pd.read_csv(RES / "dev_returns.csv", index_col=0, parse_dates=True)
fig, ax = plt.subplots(figsize=(8.6, 4.8))
for m in rets.columns:
    eq = (1 + rets[m].fillna(0)).cumprod()
    ax.plot(eq.index, eq.values, lw=2.4 if m == "distance" else 1.2,
            color=BLUE if m == "distance" else GREY, alpha=1 if m == "distance" else 0.75)
    ax.annotate(NAMES[m].replace("\n", " "), (eq.index[-1], eq.values[-1]), xytext=(4, 0),
                textcoords="offset points", fontsize=8, va="center",
                color=BLUE if m == "distance" else INK)
ax.axhline(1, color=INK, lw=0.6)
ax.set_ylabel("Growth of 1 unit (after default costs)")
ax.set_title("REAL data: development period, after default costs",
             loc="left", fontsize=10, fontweight="bold")
save(fig, "05_equity_dev.png")
print("charts written:", sorted(p.name for p in OUT.glob("*.png")))
