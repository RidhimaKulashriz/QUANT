"""Spectral view of spreads (REAL, development period).

For each accepted distance-method pair-window:
  - fit the OLS hedge of log(y) on log(x) over the TRAINING span (504 days);
  - form the spread over the TEST span (126 days);
  - take the periodogram (linearly detrended) and the power share in three period bands.

Control: the same statistics for the same stock x paired with 5 random other
stocks in the same window (seeded). If accepted pairs are real cointegrated
relationships, their power should concentrate in slower bands than the control.

Writes results/spectral_view.json. The spread here is an OLS log-spread, not
the distance method's exact spread, so it is a labelled construction.
"""
from __future__ import annotations

import json
import random
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
BANDS = [(2, 10), (10, 40), (40, 126)]  # period in trading days


def periodogram(spread: np.ndarray):
    n = len(spread)
    t = np.arange(n, dtype=float)
    coef = np.polyfit(t, spread, 1)  # remove linear trend to avoid leakage into the lowest bin
    s = spread - np.polyval(coef, t)

    spec = np.abs(np.fft.rfft(s)) ** 2
    freqs = np.fft.rfftfreq(n, d=1.0)  # cycles per day
    keep = freqs > 0
    periods = 1.0 / freqs[keep]
    power = spec[keep]
    return periods, power


def band_shares(spread: np.ndarray) -> dict:
    periods, power = periodogram(spread)
    total = power.sum()
    out = {}
    for lo, hi in BANDS:
        upper = periods <= hi if hi == BANDS[-1][1] else periods < hi
        m = (periods >= lo) & upper
        out[f"{lo}-{hi}d"] = float(power[m].sum() / total) if total > 0 else 0.0
    out["dominant_period_days"] = float(periods[np.argmax(power)])
    return out


def ols_hedge(ly: np.ndarray, lx: np.ndarray) -> float:
    X = np.column_stack([np.ones_like(lx), lx])
    beta = np.linalg.lstsq(X, ly, rcond=None)[0]
    return float(beta[1])


def spread_for(log_panel, y: str, x: str, tr_slice: slice, te_slice: slice):
    ly, lx = log_panel[y].values, log_panel[x].values
    b = ols_hedge(ly[tr_slice], lx[tr_slice])
    return (ly - b * lx)[te_slice]


def main() -> None:
    import sys
    sys.path.insert(0, str(ROOT / "src"))
    from jodicheck.config import load_config
    from jodicheck.study import load_study_panel

    cfg = load_config().raw
    panel, _, _ = load_study_panel(cfg)
    log_panel = np.log(panel.astype(float).ffill())
    index = panel.index
    tr_days = cfg["backtest"]["train_days"]
    te_days = cfg["backtest"]["test_days"]
    study = json.loads((RES / "study.json").read_text())
    windows = study["dev_selected_pairs_per_window"]["distance"]
    stocks = [c for c in panel.columns if c != "^NSEI"]
    rng = random.Random(20261227)

    accepted_rows, control_rows = [], []
    for w in windows:
        if not w["pairs"]:
            continue
        start = index.get_loc(index[index >= np.datetime64(w["test_start"][:10])][0])
        tr = slice(start - tr_days, start)
        te = slice(start, start + te_days)
        if start - tr_days < 0 or start + te_days > len(index):
            continue
        for x, y, _, _ in w["pairs"]:
            sp = spread_for(log_panel, y, x, tr, te)
            if np.isfinite(sp).all():
                accepted_rows.append({"window": w["test_start"][:10], "pair": f"{y}~{x}", **band_shares(sp)})
            # control: y paired with 5 random other stocks in the same window
            others = [s for s in stocks if s not in (x, y)]
            for c in rng.sample(others, 5):
                csp = spread_for(log_panel, y, c, tr, te)
                if np.isfinite(csp).all():
                    control_rows.append({"window": w["test_start"][:10], "pair": f"{y}~{c}", **band_shares(csp)})

    def summary(rows):
        keys = [f"{lo}-{hi}d" for lo, hi in BANDS]
        return {k: round(float(np.mean([r[k] for r in rows])), 4) for k in keys} | {
            "n": len(rows),
            "median_dominant_period_days": float(np.median([r["dominant_period_days"] for r in rows])),
        }

    slow = f"{BANDS[-1][0]}-{BANDS[-1][1]}d"
    a = np.array([r[slow] for r in accepted_rows])
    c = np.array([r[slow] for r in control_rows])
    brng = np.random.default_rng(20261227)
    diffs = np.array([brng.choice(a, len(a)).mean() - brng.choice(c, len(c)).mean() for _ in range(2000)])
    result = {
        "label": "REAL",
        "slow_band_difference_accepted_minus_control": {
            "estimate": round(float(a.mean() - c.mean()), 4),
            "ci95_bootstrap": [round(float(np.quantile(diffs, 0.025)), 4), round(float(np.quantile(diffs, 0.975)), 4)],
            "bootstrap_reps": 2000,
            "note": "Resampling is independent within each group; pair-windows are not independent (shared stocks and windows).",
        },
        "construction": "OLS log-spread fitted on the 504-day training span, periodogram over the 126-day test span; control = same stock with 5 random other stocks per window (seed 20261227)",
        "limitation": "Test span is 126 points, so the lowest frequencies are coarse. The OLS spread is not the distance method's spread.",
        "bands_days": [list(b) for b in BANDS],
        "accepted": summary(accepted_rows),
        "control": summary(control_rows),
        "accepted_rows": accepted_rows,
        "control_rows": control_rows,
    }
    (RES / "spectral_view.json").write_text(json.dumps(result, indent=1))
    print(json.dumps({k: result[k] for k in ("accepted", "control")}, indent=1))


if __name__ == "__main__":
    main()
