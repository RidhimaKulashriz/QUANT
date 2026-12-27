"""Test the health label itself.

Question: did pairs labelled Healthy stay cointegrated over the next 126 days
more often than pairs labelled Broken? Report the answer even if it is no.

Run with:  python -m jodicheck.health_test
Uses development data only (the holdout is never touched here).
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats as sps

from .config import load_config
from .health import health_label
from .stats.cointegration import engle_granger
from .study import load_study_panel

FORWARD = 126                    # about six months of trading days
CHECKPOINTS = list(range(21, FORWARD + 1, 21))


def warning_lift(warn, broke) -> dict:
    """Does a warning flag predict breaks better than the base rate?

    Precision alone is not enough: if most pairs break anyway, a flag that
    always fires has high precision and no skill. The lift is P(break | warn)
    divided by the base rate. The flag has skill only if the lift is at least
    1.5 AND a two-proportion z-test gives p < 0.01.
    """
    warn = np.asarray(warn, dtype=bool)
    broke = np.asarray(broke, dtype=bool)
    base = float(broke.mean()) if len(broke) else float("nan")
    n1, n0 = int(warn.sum()), int((~warn).sum())
    p1 = float(broke[warn].mean()) if n1 else float("nan")
    p0 = float(broke[~warn].mean()) if n0 else float("nan")
    lift = p1 / base if base and np.isfinite(p1) else float("nan")
    pooled = float(broke.mean())
    se = math.sqrt(pooled * (1 - pooled) * (1 / n1 + 1 / n0)) if n1 and n0 and 0 < pooled < 1 else float("nan")
    z = (p1 - p0) / se if se and se > 0 else float("nan")
    p_val = float(2 * sps.norm.sf(abs(z))) if np.isfinite(z) else float("nan")
    has_skill = bool(np.isfinite(lift) and np.isfinite(p_val) and lift >= 1.5 and p_val < 0.01)
    return {"base_rate": base, "precision": p1, "precision_without_warning": p0,
            "lift": lift, "z": z, "p_value": p_val, "n_warn": n1, "n_no_warn": n0,
            "has_skill": has_skill}


def _coint_p(y: pd.Series, x: pd.Series) -> float:
    return float(engle_granger(np.log(y), np.log(x)).coint_p)


def run(step: int = 63) -> dict:
    cfg = load_config().raw
    panel, sector_of, _ = load_study_panel(cfg)
    holdout_start = panel.index[-252]
    dev = panel[panel.index < holdout_start]
    rows = []
    start_pos = 756                       # 504 prior days + 252 label days
    for pos in range(start_pos, len(dev) - FORWARD, step):
        asof = dev.index[pos]
        hist = dev.iloc[: pos + 1]
        fwd = dev.iloc[pos + 1: pos + 1 + FORWARD]
        for sec in sorted(set(sector_of.values())):
            members = [t for t in dev.columns if sector_of.get(t) == sec]
            for i in range(len(members)):
                for j in range(i + 1, len(members)):
                    x_h, y_h = hist[members[i]].dropna(), hist[members[j]].dropna()
                    common = x_h.index.intersection(y_h.index)
                    if len(common) < start_pos:
                        continue
                    x_h, y_h = x_h.loc[common], y_h.loc[common]
                    lab = health_label(x_h, y_h)
                    x_f, y_f = fwd[members[i]].dropna(), fwd[members[j]].dropna()
                    cf = x_f.index.intersection(y_f.index)
                    if len(cf) < FORWARD:
                        continue
                    still = _coint_p(y_f.loc[cf], x_f.loc[cf]) < 0.05
                    # first checkpoint where the trailing 126 days stop passing the test
                    first_fail = None
                    for k in CHECKPOINTS:
                        xs = dev[members[i]].iloc[pos + k - 125: pos + k + 1].dropna()
                        ys = dev[members[j]].iloc[pos + k - 125: pos + k + 1].dropna()
                        cc = xs.index.intersection(ys.index)
                        if len(cc) < 100:
                            continue
                        if _coint_p(ys.loc[cc], xs.loc[cc]) >= 0.05:
                            first_fail = k
                            break
                    rows.append({"asof": str(asof.date()), "pair": f"{members[i]}-{members[j]}",
                                 "sector": sec, "label": lab.label, "points": lab.points,
                                 "still_cointegrated": bool(still), "first_fail_day": first_fail})
    df = pd.DataFrame(rows)
    out = {"n_observations": int(len(df)), "forward_days": FORWARD, "step_days": step,
           "period_end_of_test": str(dev.index[-1].date())}
    if df.empty:
        out["note"] = "no observations"
        return out
    rates = df.groupby("label")["still_cointegrated"].agg(["mean", "count"]).reindex(["Healthy", "Weakening", "Broken"])
    out["stay_rate_by_label"] = {k: {"rate": float(v["mean"]), "n": int(v["count"])}
                                 for k, v in rates.dropna(how="all").iterrows()}
    h = df[df.label == "Healthy"]["still_cointegrated"]
    b = df[df.label == "Broken"]["still_cointegrated"]
    if len(h) and len(b):
        p1, p2 = h.mean(), b.mean()
        pooled = (h.sum() + b.sum()) / (len(h) + len(b))
        se = math.sqrt(pooled * (1 - pooled) * (1 / len(h) + 1 / len(b))) if 0 < pooled < 1 else float("nan")
        z = (p1 - p2) / se if se and se > 0 else float("nan")
        out["healthy_minus_broken"] = {"difference": float(p1 - p2),
                                       "z": float(z), "p_value_two_sided": float(2 * sps.norm.sf(abs(z))) if np.isfinite(z) else float("nan")}
    warned = df.label != "Healthy"
    broke = ~df.still_cointegrated
    tp = int((warned & broke).sum())
    out["warning"] = {
        "lift_vs_base_rate": warning_lift(warned.values, broke.values),
        "precision_break_given_warning": float(tp / warned.sum()) if warned.sum() else float("nan"),
        "recall_warning_given_break": float(tp / broke.sum()) if broke.sum() else float("nan"),
        "warnings": int(warned.sum()), "breaks": int(broke.sum()),
        "median_first_fail_day_among_true_warnings": float(df[warned & broke]["first_fail_day"].median())
        if (warned & broke).sum() else float("nan"),
        "share_of_true_warnings_failing_by_day_21": float((df[warned & broke]["first_fail_day"] == 21).mean())
        if (warned & broke).sum() else float("nan"),
    }
    out["label_counts"] = df["label"].value_counts().to_dict()
    Path("results").mkdir(exist_ok=True)
    df.to_csv(Path("results/health_observations.csv"), index=False)
    Path("results/health_test.json").write_text(json.dumps(out, indent=2, default=float))
    return out


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, default=float))
