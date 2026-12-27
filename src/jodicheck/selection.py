"""Pair selection inside a single training window.

Selection is recomputed from scratch in every training window, so it never uses
future information. We require each log price to be non-stationary (ADF) while
its daily change is stationary (KPSS), a cointegrating relation by both
Engle-Granger and Johansen, a positive hedge ratio and a half-life in a sane
range. Benjamini-Hochberg controls false positives across all pairs tested.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .stats.cointegration import engle_granger, johansen_rank
from .stats.correction import benjamini_hochberg
from .stats.halflife import half_life_ols
from .stats.stationarity import is_valid_logprice


@dataclass
class PairCandidate:
    x: str
    y: str
    sector: str
    eg_p: float
    johansen_ok: bool
    hedge: float
    half_life: float
    adf_p_x: float
    adf_p_y: float
    kpss_p_x: float
    kpss_p_y: float
    accepted: bool = False
    bh_q: float = 1.0


def evaluate_pair(x: pd.Series, y: pd.Series, cfg: dict) -> PairCandidate:
    s = cfg["selection"]
    log_x, log_y = np.log(x.astype(float)), np.log(y.astype(float))
    ax = is_valid_logprice(log_x, s["adf_p_max"], s["kpss_p_min"])
    ay = is_valid_logprice(log_y, s["adf_p_max"], s["kpss_p_min"])
    eg = engle_granger(y, x)
    jr = johansen_rank(pd.DataFrame({x.name: x, y.name: y}))
    hl = half_life_ols(eg.spread)
    hedge_ok = (eg.hedge_ratio > 0) or (not s.get("require_positive_hedge", True))
    hl_ok = s["half_life_min"] <= hl <= s["half_life_max"]
    # stationarity validity is a hard filter
    valid = ax and ay
    cand = PairCandidate(
        x=x.name, y=y.name, sector="", eg_p=float(eg.coint_p),
        johansen_ok=bool(jr["ok"]), hedge=float(eg.hedge_ratio),
        half_life=float(hl), adf_p_x=0.0, adf_p_y=0.0, kpss_p_x=0.0, kpss_p_y=0.0,
    )
    cand.accepted = bool(valid and cand.johansen_ok and hedge_ok and hl_ok)
    return cand


def select_pairs(
    panel: pd.DataFrame, sector_of: dict[str, str], cfg: dict
) -> list[PairCandidate]:
    """Run selection on ``panel`` (a training window). ``sector_of`` maps ticker
    to sector. Returns accepted candidates (BH-corrected), capped later."""
    s = cfg["selection"]
    tickers = [t for t in panel.columns if t in sector_of]
    # Group by sector.
    by_sector: dict[str, list[str]] = {}
    for t in tickers:
        by_sector.setdefault(sector_of[t], []).append(t)

    candidates: list[PairCandidate] = []
    for sector, members in by_sector.items():
        members = [m for m in members if m in panel.columns]
        for i in range(len(members)):
            for j in range(i + 1, len(members)):
                x = panel[members[i]].dropna()
                y = panel[members[j]].dropna()
                common = x.index.intersection(y.index)
                if len(common) < 100:
                    continue
                x, y = x.loc[common], y.loc[common]
                cand = evaluate_pair(x, y, cfg)
                cand.sector = sector
                candidates.append(cand)

    return accept_pairs(candidates, s["bh_fdr"])


def accept_pairs(candidates: list[PairCandidate], fdr: float) -> list[PairCandidate]:
    """Benjamini-Hochberg over EVERY pair tested, then keep those that also pass the filters.

    The family of hypotheses is all candidate pairs, not only the survivors of the
    hard filters. Filtering first would shrink the family and make the correction too lenient.
    """
    rejected = benjamini_hochberg([c.eg_p for c in candidates], fdr)
    accepted = [c for c, ok in zip(candidates, rejected, strict=True) if ok and c.accepted]
    accepted.sort(key=lambda c: c.eg_p)
    return accepted
