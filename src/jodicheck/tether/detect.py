"""Score a plain cointegration detector against the synthetic truth (label: SYNTHETIC).

The detector only sees a trailing window ending at each evaluation day, so it uses
past data only. A pair is 'flagged' on a day if the Engle-Granger p-value on the trailing
window is below alpha.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from statsmodels.tsa.stattools import coint


def flags_over_time(prices: pd.DataFrame, truth: pd.DataFrame, window: int = 250,
                    step: int = 20, alpha: float = 0.05) -> pd.DataFrame:
    rows = []
    days = range(window, len(prices), step)
    for _, row in truth.iterrows():
        a = np.log(prices[f"{row.pair}_A"].values)
        b = np.log(prices[f"{row.pair}_B"].values)
        for t in days:
            _, p, _ = coint(a[t - window:t], b[t - window:t], trend="c", autolag="AIC")
            rows.append({"pair": row.pair, "kind": row.kind, "day": t, "p": float(p),
                         "flag": bool(p < alpha)})
    return pd.DataFrame(rows)


def score(flags: pd.DataFrame, truth: pd.DataFrame, horizon_after_break: int = 400) -> dict:
    """Summarise what the detector finds, misses and falsely detects, by kind."""
    out = {}
    for kind in ["true", "fake", "broken"]:
        out[kind] = {"pairs": int((truth.kind == kind).sum())}
    # True pairs: share of evaluation days flagged (should be high).
    t = flags[flags.kind == "true"]
    out["true"]["flag_rate"] = float(t.flag.mean())
    out["true"]["missed_rate"] = float(1 - t.flag.mean())
    # Fake pairs: share of days flagged (a false detection each time).
    fk = flags[flags.kind == "fake"]
    out["fake"]["false_detection_rate"] = float(fk.flag.mean())
    # Broken pairs. A break is DETECTED when the detector first stops flagging the pair
    # after break_day (a non-flag evaluation day). Delay = that day minus break_day.
    # Before the break the pair should be flagged; that rate is reported too.
    br = truth[truth.kind == "broken"]
    before, delays, missed = [], [], 0
    for _, row in br.iterrows():
        pf = flags[flags.pair == row.pair]
        before.append(pf[pf.day < row.break_day].flag.mean())
        after = pf[(pf.day >= row.break_day) & (pf.day < row.break_day + horizon_after_break)]
        cleared = after[~after.flag]
        if len(cleared) == 0:
            missed += 1
        else:
            delays.append(float(cleared.day.min() - row.break_day))
    out["broken"]["flag_rate_before_break"] = float(np.mean(before))
    out["broken"]["missed_breaks"] = int(missed)
    out["broken"]["median_detection_delay_days"] = float(np.median(delays)) if delays else None
    out["broken"]["horizon_days"] = horizon_after_break
    return out
