"""Proof-against-luck tests.

Each function answers one question a skeptic would ask:

* block_bootstrap_sharpe_ci: how uncertain is the Sharpe ratio?
* random_timing_pvalue: would the same positions do as well at random times?
* deflated_sharpe: after trying many settings, is the best Sharpe still real?
* spa_pvalue: does any method beat the simple baseline (Hansen's SPA idea)?
* pbo_cscv: how often does the best in-sample choice fail out of sample?

Simplifications are listed in DECISIONS.md and the README.
"""

from __future__ import annotations

import itertools
import math

import numpy as np
from scipy import stats as sps


def _sharpe_daily(r: np.ndarray) -> float:
    sd = r.std(ddof=1)
    return float(r.mean() / sd) if sd > 0 else 0.0


def block_bootstrap_sharpe_ci(r, n_paths: int = 1000, block: int = 21, seed: int = 0,
                              alpha: float = 0.05) -> dict:
    """Stationary block bootstrap (Politis-Romano). Keeps short-term dependence."""
    x = np.asarray(r, dtype=float)
    x = x[np.isfinite(x)]
    n = len(x)
    rng = np.random.default_rng(seed)
    p = 1.0 / block
    sharpes = np.empty(n_paths)
    for k in range(n_paths):
        out = np.empty(n)
        idx = rng.integers(n)
        for t in range(n):
            if t > 0 and rng.random() < p:
                idx = rng.integers(n)
            else:
                idx = (idx + 1) % n
            out[t] = x[idx]
        sharpes[k] = _sharpe_daily(out)
    ann = math.sqrt(252)
    lo, hi = np.quantile(sharpes, [alpha / 2, 1 - alpha / 2])
    return {"sharpe_daily": _sharpe_daily(x), "sharpe_ann": _sharpe_daily(x) * ann,
            "ci_low_ann": float(lo * ann), "ci_high_ann": float(hi * ann),
            "n_paths": n_paths, "block": block}


def random_timing_pvalue(windows: list[tuple[np.ndarray, np.ndarray]], n_shifts: int = 5000,
                         seed: int = 0) -> dict:
    """Shift each window's positions by a random number of days (wrapping inside
    the window) and compare the before-cost P&L with the observed one.

    ``windows`` is a list of (held_positions, moves), one pair per test window.
    ``held`` is the executed position each day and ``moves`` is the per-unit
    spread move each day. The statistic is sum(held[t-1] * moves[t]).
    If the strategy's timing matters, the observed P&L should beat most shifts.
    """
    prepared = []
    for held, move in windows:
        held = np.asarray(held, float)
        move = np.where(np.isfinite(np.asarray(move, float)), np.asarray(move, float), 0.0)
        prepared.append((held, move))

    def pnl(shifts: list[int]) -> float:
        tot = 0.0
        for (held, mv), s in zip(prepared, shifts, strict=True):
            n = len(held)
            if n < 2:
                continue
            h = np.roll(held, s % n)
            tot += float(np.dot(h[:-1], mv[1:]))
        return tot

    observed = pnl([0] * len(prepared))
    rng = np.random.default_rng(seed)
    null = np.empty(n_shifts)
    for k in range(n_shifts):
        shifts = [int(rng.integers(len(h))) if len(h) > 1 else 0 for h, _ in prepared]
        null[k] = pnl(shifts)
    p = float((np.sum(null >= observed) + 1) / (n_shifts + 1))
    return {"observed_gross_pnl": observed, "null_mean": float(null.mean()),
            "p_value": p, "n_shifts": n_shifts}


def deflated_sharpe(returns, n_trials: int, trial_sharpes: np.ndarray | None = None) -> dict:
    """Deflated Sharpe Ratio (Bailey and Lopez de Prado, 2014), daily units.

    Asks: what is the chance the best of n_trials random strategies would look
    this good? The result is the probability that the true Sharpe is > 0 after
    correcting for the number of trials tried.
    """
    r = np.asarray(returns, float)
    r = r[np.isfinite(r)]
    T = len(r)
    sr = _sharpe_daily(r)
    skew = float(sps.skew(r))
    kurt = float(sps.kurtosis(r, fisher=False))
    if trial_sharpes is not None and len(trial_sharpes) > 1:
        v = float(np.var(trial_sharpes, ddof=1))
    else:
        v = 1.0 / T  # variance of a Sharpe estimate under no skill
    n = max(int(n_trials), 1)
    gamma = 0.5772156649
    if n > 1:
        sr0 = math.sqrt(v) * ((1 - gamma) * sps.norm.ppf(1 - 1.0 / n)
                              + gamma * sps.norm.ppf(1 - 1.0 / (n * math.e)))
    else:
        sr0 = 0.0
    denom = math.sqrt(max(1e-12, 1 - skew * sr + (kurt - 1) / 4 * sr * sr))
    z = (sr - sr0) * math.sqrt(T - 1) / denom
    return {"sharpe_daily": sr, "sr_benchmark_daily": float(sr0), "n_trials": n,
            "dsr_probability": float(sps.norm.cdf(z)), "skew": skew, "kurtosis": kurt, "T": T}


def spa_pvalue(loss_diffs: np.ndarray, n_boot: int = 1000, block: int = 21, seed: int = 0) -> dict:
    """Simplified Hansen (2005) SPA test.

    ``loss_diffs`` is (T, K): for each of K methods, its daily return minus the
    baseline's return. The statistic is the best standardised mean. Bootstrap
    uses stationary blocks, and the recentring follows Hansen's rule so that
    clearly bad methods do not dilute the p-value.
    """
    d = np.asarray(loss_diffs, float)
    d = np.where(np.isfinite(d), d, 0.0)
    T, K = d.shape
    mu = d.mean(axis=0)
    sd = d.std(axis=0, ddof=1)
    sd = np.where(sd > 0, sd, np.nan)
    t_obs = np.sqrt(T) * mu / sd
    stat = float(np.nanmax(t_obs)) if np.isfinite(t_obs).any() else 0.0
    thresh = -np.sqrt(2 * np.log(np.log(max(T, 4))))
    mu_c = np.where(t_obs <= thresh, mu, 0.0)
    rng = np.random.default_rng(seed)
    p = 1.0 / block
    boots = np.empty(n_boot)
    for b in range(n_boot):
        idx = np.empty(T, dtype=int)
        idx[0] = rng.integers(T)
        for t in range(1, T):
            idx[t] = rng.integers(T) if rng.random() < p else (idx[t - 1] + 1) % T
        # Demean before resampling. The null is then centred at zero, and only the
        # recentring term mu_c moves it. Resampling the raw differences centres the
        # bootstrap on the observed mean, which made clearly better methods look average.
        db = d[idx] - mu
        mb = db.mean(axis=0)
        tb = np.sqrt(T) * (mb - mu_c) / sd
        boots[b] = np.nanmax(tb) if np.isfinite(tb).any() else 0.0
    p_val = float((np.sum(boots >= stat) + 1) / (n_boot + 1))
    return {"statistic": stat, "p_value": p_val, "n_boot": n_boot, "n_methods": K}


def pbo_cscv(returns_matrix: np.ndarray, n_splits: int = 10) -> dict:
    """Probability of Backtest Overfitting by CSCV (Bailey et al., 2015).

    ``returns_matrix`` is (T, N): N trial strategies (settings or methods) over
    T days. Split time into S blocks. For every way to pick half the blocks as
    in-sample, choose the best trial in-sample, then ask where it ranks
    out-of-sample. PBO = share of splits where it ranks in the bottom half.
    """
    M = np.asarray(returns_matrix, float)
    T, N = M.shape
    S = n_splits - (n_splits % 2)
    blocks = np.array_split(np.arange(T), S)
    logits = []
    for combo in itertools.combinations(range(S), S // 2):
        is_idx = np.concatenate([blocks[i] for i in combo])
        oos_idx = np.concatenate([blocks[i] for i in range(S) if i not in combo])
        sr_is = np.array([_sharpe_daily(M[is_idx, j]) for j in range(N)])
        sr_oos = np.array([_sharpe_daily(M[oos_idx, j]) for j in range(N)])
        best = int(np.argmax(sr_is))
        rank = (sps.rankdata(sr_oos)[best]) / (N + 1)  # relative rank in (0,1)
        rank = min(max(rank, 1e-6), 1 - 1e-6)
        logits.append(math.log(rank / (1 - rank)))
    logits = np.array(logits)
    return {"pbo": float(np.mean(logits <= 0)), "n_combinations": len(logits),
            "median_logit": float(np.median(logits)), "n_trials": N, "n_splits": S}
