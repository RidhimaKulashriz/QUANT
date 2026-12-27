"""Benjamini-Hochberg false-discovery-rate correction.

When many pairs are tested, some will look cointegrated by chance. BH controls
the expected fraction of false positives among the rejected pairs.
"""

from __future__ import annotations


def benjamini_hochberg(pvals: list[float], fdr: float = 0.10) -> list[bool]:
    """Return a boolean mask: True where the pair is rejected (significant).

    Standard step-up rule: sort the p-values, find the largest rank k with
    p_(k) <= k/m * fdr, and reject every hypothesis with rank <= k. ``pvals``
    may contain NaN entries (failed tests); those are never rejected and do
    not count toward m.
    """
    valid = [(p, i) for i, p in enumerate(pvals) if p == p]
    m = len(valid)
    rejected = [False] * len(pvals)
    if m == 0:
        return rejected
    valid.sort(key=lambda t: t[0])
    largest_rank = -1
    for rank, (p, _) in enumerate(valid, start=1):
        if p <= rank / m * fdr:
            largest_rank = rank
    for rank, (_, idx) in enumerate(valid, start=1):
        if rank <= largest_rank:
            rejected[idx] = True
    return rejected


def bh_adjusted_pvalues(pvals: list[float], fdr: float = 0.10) -> list[float]:
    """Return BH-adjusted p-values (q-values)."""
    n = len(pvals)
    order = sorted(range(n), key=lambda i: (pvals[i] if pvals[i] == pvals[i] else 1.0))
    adj = [1.0] * n
    prev = 1.0
    for rank in range(n - 1, -1, -1):
        idx = order[rank]
        p = pvals[idx]
        if p != p:
            adj[idx] = 1.0
            continue
        val = min(prev, p * n / (rank + 1))
        adj[idx] = val
        prev = val
    return [min(a, 1.0) for a in adj]
