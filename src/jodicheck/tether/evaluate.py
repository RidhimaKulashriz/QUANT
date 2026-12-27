"""Fit and score the Bond Fragility Score against baselines. Probabilities, not decisions."""
from __future__ import annotations

import numpy as np
import pandas as pd
import statsmodels.api as sm

from .bfs import FEATURES


def brier(p, y) -> float:
    p, y = np.asarray(p, float), np.asarray(y, float)
    return float(np.mean((p - y) ** 2))


def log_loss(p, y, eps: float = 1e-6) -> float:
    p = np.clip(np.asarray(p, float), eps, 1 - eps)
    y = np.asarray(y, float)
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


def reliability(p, y, bins: int = 10) -> tuple[float, pd.DataFrame]:
    """Expected calibration error and the reliability table (equal-width bins)."""
    p, y = np.asarray(p, float), np.asarray(y, float)
    idx = np.minimum((p * bins).astype(int), bins - 1)
    rows, ece = [], 0.0
    for b in range(bins):
        m = idx == b
        if not m.any():
            continue
        mp, my = float(p[m].mean()), float(y[m].mean())
        ece += m.sum() / len(p) * abs(mp - my)
        rows.append({"bin": b, "mean_p": mp, "obs_rate": my, "n": int(m.sum())})
    return float(ece), pd.DataFrame(rows)


def _logit(X: np.ndarray, y: np.ndarray):
    model = sm.Logit(y, sm.add_constant(X, has_constant="add"))
    return model.fit(disp=0, maxiter=200)


def fit_predict(train: pd.DataFrame, test: pd.DataFrame) -> dict:
    """Train on `train` only. Returns predictions for `test` from three models."""
    mu, sd = train[FEATURES].mean(), train[FEATURES].std().replace(0, 1)
    Xtr = ((train[FEATURES] - mu) / sd).values
    Xte = ((test[FEATURES] - mu) / sd).values
    ytr = train["y"].values
    bfs = _logit(Xtr, ytr)
    pv = _logit(train[["p0"]].values, ytr)
    base = float(ytr.mean())
    return {
        "bfs": np.asarray(bfs.predict(sm.add_constant(Xte, has_constant="add"))),
        "pvalue": np.asarray(pv.predict(sm.add_constant(test[["p0"]].values, has_constant="add"))),
        "base_rate": np.full(len(test), base),
        "coef": {k: float(v) for k, v in zip(["const"] + FEATURES, bfs.params, strict=True)},
    }


def summarise(p: np.ndarray, y: np.ndarray) -> dict:
    ece, table = reliability(p, y)
    return {"brier": brier(p, y), "log_loss": log_loss(p, y), "ece": ece,
            "reliability": table.to_dict(orient="records")}


def pair_bootstrap(test: pd.DataFrame, preds: dict, reps: int = 500, seed: int = 0) -> dict:
    """95% intervals for Brier differences, resampling whole pairs (rows of one pair stay together)."""
    rng = np.random.default_rng(seed)
    pairs = test["pair"].unique()
    groups = {p: np.where(test["pair"].values == p)[0] for p in pairs}
    y = test["y"].values
    d_base, d_p = [], []
    for _ in range(reps):
        pick = rng.choice(pairs, size=len(pairs), replace=True)
        idx = np.concatenate([groups[p] for p in pick])
        b_bfs = brier(preds["bfs"][idx], y[idx])
        d_base.append(b_bfs - brier(preds["base_rate"][idx], y[idx]))
        d_p.append(b_bfs - brier(preds["pvalue"][idx], y[idx]))
    lo, hi = lambda v: float(np.percentile(v, 2.5)), lambda v: float(np.percentile(v, 97.5))  # noqa: E731
    return {"brier_bfs_minus_base_rate": {"mean": float(np.mean(d_base)), "ci95": [lo(d_base), hi(d_base)]},
            "brier_bfs_minus_pvalue": {"mean": float(np.mean(d_p)), "ci95": [lo(d_p), hi(d_p)]},
            "reps": reps}
