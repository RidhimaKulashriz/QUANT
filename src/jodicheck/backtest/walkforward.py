"""Walk-forward backtest: train 504 days, trade the next 126, roll by 126.

For every window:
1. Pair selection runs on the training days only (see ``selection.py``).
2. Each chosen pair is fitted on training days and traded on test days.
3. Any position still open at the window end is closed and its cost charged.

Portfolio rule: up to ``max_pairs`` pairs, each with equal capital (1/max_pairs
of the book). Capital not used in a window earns zero. No stock may appear in
more than ``max_pairs_per_stock`` pairs.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from ..costs import CostModel
from ..selection import select_pairs
from ..stats.cointegration import engle_granger
from ..stats.halflife import half_life_ols
from ..strategies.registry import make
from .engine import Trade, dollar_weights, run_event, run_vectorised


@dataclass
class Window:
    train_start: object
    train_end: object
    test_start: object
    test_end: object


def make_windows(index: pd.DatetimeIndex, train_days: int, test_days: int,
                 roll_days: int) -> list[Window]:
    """Walk-forward windows that move forward from the first day."""
    out: list[Window] = []
    start = 0
    while start + train_days + test_days <= len(index):
        tr_end = start + train_days
        te_end = tr_end + test_days
        out.append(Window(index[start], index[tr_end - 1], index[tr_end], index[te_end - 1]))
        start += roll_days
    return out


def make_windows_anchored(index: pd.DatetimeIndex, train_days: int, test_days: int) -> list[Window]:
    """Same windows, but the last test block ends on the last day.

    Anchoring at the end means the locked holdout is exactly the final
    ``k * test_days`` rows, with no leftover gap days.
    """
    out: list[Window] = []
    te_end = len(index) - 1
    while te_end - test_days + 1 - train_days >= 0:
        te_start = te_end - test_days + 1
        tr_end = te_start - 1
        tr_start = tr_end - train_days + 1
        out.insert(0, Window(index[tr_start], index[tr_end], index[te_start], index[te_end]))
        te_end -= test_days
    return out


def _z_window_for(hl: float, cfg: dict) -> int:
    bt = cfg["backtest"]
    if not np.isfinite(hl):
        return bt["z_window_min"]
    return int(min(bt["z_window_max"], max(bt["z_window_min"], round(bt["z_window_factor"] * hl))))


def _force_close(out, cost: CostModel, wy_last: float, wx_last: float) -> None:
    """Close any open position at the last close of the window and charge it."""
    if len(out.positions) == 0:
        return
    last = float(out.positions.iloc[-1])
    if abs(last) < 1e-9 or not (np.isfinite(wy_last) and np.isfinite(wx_last)):
        return
    close_cost = abs(last) * cost.rebalance_cost(wy_last, wx_last)
    rets = out.returns.copy()
    rets.iloc[-1] = rets.iloc[-1] - close_cost
    out.returns = rets
    out.equity = (1.0 + rets).cumprod()
    out.total_cost += close_cost
    # Record the open trade. It was closed by the window end, not by a rule.
    pos = out.positions.values
    j = len(pos) - 1
    while j > 0 and pos[j - 1] != 0.0:
        j -= 1
    idx = out.positions.index
    z = out.z.values
    out.trades.append(Trade(
        side=int(np.sign(last)), signal_date=idx[max(j - 1, 0)], entry_date=idx[j],
        exit_date=idx[-1],
        entry_z=float(z[j - 1]) if j > 0 and np.isfinite(z[j - 1]) else 0.0,
        exit_z=float(z[-1]) if np.isfinite(z[-1]) else 0.0,
        pnl=float(rets.iloc[j:].sum()), reason="forced_window_end",
    ))
    out.n_trades = len(out.trades)
    out.positions.iloc[-1] = 0.0


def run_pair_window(
    panel: pd.DataFrame, x: str, y: str, method_name: str, cfg: dict, cost: CostModel,
    window: Window, engine: str = "vectorised", basket: pd.DataFrame | None = None,
    capital: float = 1.0,
) -> dict:
    # ``capital`` only scales the cost-per-unit ratio, so returns stay per unit.
    """Fit on the window's training days and trade its test days."""
    basket = panel if basket is None else basket
    # The index is a benchmark, not a tradable leg. It must never enter a basket fit.
    basket = basket.drop(columns=[c for c in ("^NSEI",) if c in basket.columns])
    tr = panel.loc[window.train_start:window.train_end]
    te = panel.loc[window.test_start:window.test_end]
    tx, ty = tr[x], tr[y]
    ex, ey = te[x], te[y]
    train_eg = engle_granger(ty, tx)
    train_hl = half_life_ols(train_eg.spread)
    z_win = _z_window_for(train_hl, cfg)
    method = make(method_name)
    method.fit(tx, ty)
    res = method.generate(
        tx, ty, ex, ey, z_window=z_win, cost_fraction=cost.round_trip_fraction(),
        panel_train=basket.loc[window.train_start:window.train_end],
        panel_test=basket.loc[window.test_start:window.test_end],
    )
    runner = run_event if engine == "event" else run_vectorised
    out = runner(res.spread, res.hedge, ex, ey, cfg, cost, capital, train_hl, res.meta)
    h_arr = np.asarray(res.hedge.values if hasattr(res.hedge, "values") else np.full(len(ex), float(res.hedge)), dtype=float)
    wy, wx = dollar_weights(ex.values.astype(float), ey.values.astype(float), h_arr)
    _force_close(out, cost, wy[-1], wx[-1])
    return {"pair": (x, y), "method": method_name, "outcome": out, "z_window": z_win,
            "train_half_life": train_hl}


def backtest_pair(panel: pd.DataFrame, x: str, y: str, method_name: str, cfg: dict,
                  cost: CostModel, engine: str = "vectorised",
                  basket: pd.DataFrame | None = None,
                  windows: list[Window] | None = None) -> dict:
    """One pair across all walk-forward windows (fixed pair, no selection)."""
    bt = cfg["backtest"]
    windows = windows or make_windows(panel.index, bt["train_days"], bt["test_days"], bt["roll_days"])
    rets, trades, n_cost = [], [], 0.0
    for w in windows:
        r = run_pair_window(panel, x, y, method_name, cfg, cost, w, engine, basket)
        rets.append(r["outcome"].returns)
        trades.extend(r["outcome"].trades)
        n_cost += r["outcome"].total_cost
    net = pd.concat(rets)
    return {"pair": (x, y), "method": method_name, "returns": net,
            "equity": (1.0 + net).cumprod(), "trades": trades,
            "n_trades": len(trades), "total_cost": n_cost,
            "net_return": float((1.0 + net).prod() - 1.0)}


def pick_pairs(train_panel: pd.DataFrame, sector_of: dict[str, str], cfg: dict):
    """Select up to ``max_pairs`` pairs with at most ``max_pairs_per_stock`` each."""
    bt = cfg["backtest"]
    candidates = select_pairs(train_panel, sector_of, cfg)
    chosen, use = [], {}
    for c in candidates:  # already sorted by Engle-Granger p-value
        if len(chosen) >= bt["max_pairs"]:
            break
        if use.get(c.x, 0) >= bt["max_pairs_per_stock"] or use.get(c.y, 0) >= bt["max_pairs_per_stock"]:
            continue
        chosen.append(c)
        use[c.x] = use.get(c.x, 0) + 1
        use[c.y] = use.get(c.y, 0) + 1
    return chosen, len(candidates)


def avg_holding_days(trades) -> float:
    """Average trading days from entry to exit over all closed trades."""
    if not trades:
        return float("nan")
    return float(np.mean([len(pd.bdate_range(t.entry_date, t.exit_date)) for t in trades]))


def run_portfolio(panel: pd.DataFrame, sector_of: dict[str, str], cfg: dict,
                  method_name: str, cost: CostModel, engine: str = "vectorised",
                  windows: list[Window] | None = None,
                  selection_cache: dict | None = None) -> dict:
    """Walk-forward portfolio: selection each window, equal capital per pair.

    Pair selection depends only on training data, not on the method or the
    costs, so ``selection_cache`` lets many runs share one selection pass.
    """
    bt = cfg["backtest"]
    windows = windows or make_windows(panel.index, bt["train_days"], bt["test_days"], bt["roll_days"])
    k = bt["max_pairs"]
    parts, log = [], []
    all_trades = []
    total_cost = 0.0
    timing_inputs = []  # (held positions, moves) for every pair-window, for the timing test
    turn_parts = []
    for w in windows:
        key = (str(w.train_start), str(w.train_end))
        if selection_cache is not None and key in selection_cache:
            chosen, n_tested = selection_cache[key]
        else:
            train = panel.loc[w.train_start:w.train_end]
            chosen, n_tested = pick_pairs(train, sector_of, cfg)
            if selection_cache is not None:
                selection_cache[key] = (chosen, n_tested)
        idx = panel.loc[w.test_start:w.test_end].index
        pair_rets = []
        r_turn = []
        for c in chosen:
            r = run_pair_window(panel, c.x, c.y, method_name, cfg, cost, w, engine)
            pair_rets.append(r["outcome"].returns)
            r_turn.append(r["outcome"].turnover)
            timing_inputs.append((r["outcome"].positions.values, r["outcome"].move.values))
            all_trades.extend(r["outcome"].trades)
            # Each pair holds 1/k of the book, so its cost is scaled the same way.
            total_cost += r["outcome"].total_cost / k
        # Pair returns are per unit of their own capital. Weight each by 1/k;
        # unused slots earn zero, so the sum is simply divided by k.
        port = (sum(pair_rets) / k) if pair_rets else pd.Series(0.0, index=idx)
        turn_parts.append(sum(r_turn) / k if r_turn else pd.Series(0.0, index=idx))
        parts.append(pd.Series(port.values, index=idx) if pair_rets else port)
        log.append({"test_start": w.test_start, "test_end": w.test_end,
                    "n_tested": n_tested, "pairs": [(c.x, c.y, round(c.eg_p, 4), round(c.half_life, 1)) for c in chosen]})
    returns = pd.concat(parts)
    turnover = pd.concat([t if isinstance(t, pd.Series) else pd.Series(t) for t in turn_parts])
    return {"method": method_name, "returns": returns, "equity": (1.0 + returns).cumprod(),
            "turnover": turnover, "avg_holding_days": avg_holding_days(all_trades),
            "trades": all_trades, "n_trades": len(all_trades), "total_cost": total_cost,
            "window_log": log, "n_windows": len(windows), "timing_inputs": timing_inputs}
