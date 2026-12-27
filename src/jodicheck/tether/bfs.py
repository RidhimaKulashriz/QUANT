"""Bond Fragility Score (BFS): a calibrated probability that a cointegrated pair breaks
within a horizon H, using only data up to the forecast date.

Definitions (fixed before fitting):
- Cointegrated at t: Engle-Granger p-value on the trailing 250 days ending at t is < 0.05.
- Break within H (label, primary, SYNTHETIC only): a pair cointegrated at t is labelled 1 if its
  planted break day lies in (t, t+H]. Labels use future information by design; features never do.
- Break within H (data label, kept as a check): 1 if the Engle-Granger p-value on the trailing 250
  days ending at t+H is >= 0.10. A first run showed this label fires on pairs that never broke
  (77% of true-pair rows), because the test has low power on these spreads. It is not used to fit.
- Features at t (prices up to t only):
  cp:     CUSUM change-point proxy of the residual over the last 120 days (not a Bayesian CPD).
  drift:  |beta_60 - beta_250| / max(|beta_250|, 0.1), the hedge-ratio drift.
  hl:     log(half-life of last 120 days / half-life of the 120 days before), clipped to [-3, 3].
  vol:    log(sd of residual over last 20 days / sd over the 250-day window).
Baselines: base rate of breaks in training data, and a logistic model on the raw p-value.
"""
from __future__ import annotations

import numpy as np
from statsmodels.tsa.stattools import coint

WIN = 250
FEATURES = ["cp", "drift", "hl", "vol"]


def _eg_p(a: np.ndarray, b: np.ndarray) -> float:
    return float(coint(a, b, trend="c", autolag="AIC")[1])


def _ols(a: np.ndarray, b: np.ndarray) -> tuple[float, float, np.ndarray]:
    X = np.column_stack([np.ones_like(a), a])
    coef = np.linalg.lstsq(X, b, rcond=None)[0]
    return float(coef[0]), float(coef[1]), b - X @ coef


def _half_life(r: np.ndarray) -> float:
    x, y = r[:-1], r[1:]
    phi = float(np.dot(x - x.mean(), y - y.mean()) / np.dot(x - x.mean(), x - x.mean()))
    phi = min(max(phi, 0.01), 0.999)
    return -np.log(2) / np.log(phi)


def features(a: np.ndarray, b: np.ndarray, t: int) -> dict:
    """Features at day t from log prices a, b. Uses a[:t+1] and b[:t+1] only."""
    aw, bw = a[t - WIN + 1: t + 1], b[t - WIN + 1: t + 1]
    _, beta250, resid = _ols(aw, bw)
    r = resid - resid.mean()
    cs = np.cumsum(r)
    cp = float(np.max(np.abs(cs[-120:])) / (r.std() * np.sqrt(len(r)) + 1e-12))
    _, beta60, _ = _ols(aw[-60:], bw[-60:])
    drift = float(abs(beta60 - beta250) / max(abs(beta250), 0.1))
    hl_recent = _half_life(resid[-120:])
    hl_prev = _half_life(resid[-240:-120])
    hl = float(np.clip(np.log(hl_recent / hl_prev), -3, 3))
    vol = float(np.log(resid[-20:].std() / (resid.std() + 1e-12) + 1e-12))
    return {"cp": cp, "drift": drift, "hl": hl, "vol": vol}


def p_trailing(a: np.ndarray, b: np.ndarray, t: int) -> float:
    return _eg_p(a[t - WIN + 1: t + 1], b[t - WIN + 1: t + 1])


def label_break(a: np.ndarray, b: np.ndarray, t: int, H: int) -> float:
    """1 if the relation is no longer cointegrated at t+H (p >= 0.10). NaN if t+H is out of range."""
    e = t + H
    if e >= len(a):
        return float("nan")
    return float(p_trailing(a, b, e) >= 0.10)


def build_rows(prices, truth, H: int = 126, step: int = 20, start: int = WIN - 1):
    """One row per (pair, t) with the pair cointegrated at t. Returns a list of dicts.

    y: planted-truth label (break day in (t, t+H]). y_data: the data-based check label.
    """
    rows = []
    T = len(prices)
    for _, tr in truth.iterrows():
        a = np.log(prices[f"{tr.pair}_A"].values)
        b = np.log(prices[f"{tr.pair}_B"].values)
        for t in range(start, T - H, step):
            p0 = p_trailing(a, b, t)
            if p0 >= 0.05:
                continue
            y_data = label_break(a, b, t, H)
            if not np.isfinite(y_data):
                continue
            bd = tr.break_day
            y = float(bd is not None and not np.isnan(bd) and t < bd <= t + H)
            row = {"pair": tr.pair, "kind": tr.kind, "t": t, "p0": p0, "y": y, "y_data": y_data}
            row.update(features(a, b, t))
            rows.append(row)
    return rows
