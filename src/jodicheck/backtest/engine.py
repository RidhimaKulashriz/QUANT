"""Two backtest engines that must agree.

Timing rule (the spec's rule, and the reason for the bookkeeping below):

* A signal is decided at the CLOSE of day t from data up to t only.
* The trade is executed at the CLOSE of day t+1.
* So the position first earns the return of day t+2.

Position convention: +1 = long the spread (long y, short hedge*x), -1 = short
the spread, 0 = flat. Returns are per unit of capital.

Two independent implementations:

* ``run_vectorised`` decides the signal with a short state loop, then does all
  the PnL and cost arithmetic on whole numpy arrays.
* ``EventSimulator`` steps bar by bar, holding its own state, an order queue
  and a book. It never calls the vectorised code.

``tests/test_engines.py`` asserts the two produce identical equity curves.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from ..costs import CostModel


@dataclass
class EngineParams:
    entry: float = 2.0
    exit: float = 0.0
    stop: float = 4.0
    time_stop_bars: int = 60
    wait_z: float = 2.0
    spread_is_z: bool = False
    z_window: int = 30


@dataclass
class Trade:
    side: int
    signal_date: object
    entry_date: object
    exit_date: object
    entry_z: float
    exit_z: float
    pnl: float
    reason: str


@dataclass
class BacktestOutcome:
    equity: pd.Series
    returns: pd.Series
    positions: pd.Series          # position held after each close (executed)
    z: pd.Series
    hedge: pd.Series
    turnover: pd.Series
    trades: list[Trade] = field(default_factory=list)
    total_cost: float = 0.0
    n_trades: int = 0
    gross: pd.Series = field(default_factory=pd.Series)   # returns before costs
    move: pd.Series = field(default_factory=pd.Series)    # per-unit spread move, position-free


def rolling_z(spread: pd.Series, window: int, spread_is_z: bool) -> pd.Series:
    """Z-score of the spread using only past-and-current values (no lookahead)."""
    if spread_is_z:
        return spread
    minp = max(5, window // 2)
    mean = spread.rolling(window, min_periods=minp).mean()
    std = spread.rolling(window, min_periods=minp).std().replace(0, np.nan)
    return (spread - mean) / std


def params_from(cfg: dict, meta: dict, half_life: float, z_window: int) -> EngineParams:
    bt = cfg["backtest"]
    hl = half_life if np.isfinite(half_life) else 15.0
    return EngineParams(
        entry=float(meta.get("entry", bt["z_entry"])),
        exit=float(meta.get("exit", bt["z_exit"])),
        stop=float(meta.get("stop", bt["z_stop"])),
        time_stop_bars=max(1, int(round(meta.get("time_stop_hl", bt["time_stop_half_lives"]) * hl))),
        wait_z=float(meta.get("wait_after_stop_z", bt["wait_after_stop_z"])),
        spread_is_z=bool(meta.get("spread_is_z", False)),
        z_window=int(meta.get("z_window", z_window)),
    )


def dollar_weights(x: np.ndarray, y: np.ndarray, hedge: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Share of gross exposure in the y leg and in the hedge (x) leg.

    With hedge h, we are long 1 unit of y and short h units of x. Their dollar
    sizes are y and h*x, so the gross exposure is y + |h|*x. Dividing by it
    keeps every pair on ONE unit of gross capital, whatever the price levels.
    Without this, a hedge near 20 would lever the book about 20 times.
    """
    hx = np.abs(hedge) * x
    denom = y + hx
    with np.errstate(divide="ignore", invalid="ignore"):
        wy = np.where(denom > 0, y / denom, np.nan)
        wx = np.where(denom > 0, hx / denom, np.nan)
    return wy, wx


def _cost_series(cost: CostModel, wy: np.ndarray, wx: np.ndarray) -> np.ndarray:
    """Cost of changing the position by one unit of gross capital, per bar."""
    out = np.zeros(len(wy))
    for i in range(len(wy)):
        if np.isfinite(wy[i]) and np.isfinite(wx[i]):
            out[i] = cost.rebalance_cost(wy[i], wx[i])
    return out


def _ret_arrays(x: pd.Series, y: pd.Series) -> tuple[np.ndarray, np.ndarray]:
    rx = x.pct_change().values
    ry = y.pct_change().values
    return rx, ry


# --------------------------------------------------------------------------
# Engine 1: vectorised
# --------------------------------------------------------------------------

def _signal_states(z: np.ndarray, p: EngineParams) -> np.ndarray:
    """Signal decided at each close. Shared rule: entry, exit, stop, time stop,
    and waiting after a stop until |z| < wait_z."""
    n = len(z)
    sig = np.zeros(n)
    state = 0.0
    entry_bar = 0
    waiting = False
    for t in range(n):
        zt = z[t]
        if not np.isfinite(zt):
            sig[t] = state
            continue
        if waiting:
            if abs(zt) < p.wait_z:
                waiting = False
            sig[t] = 0.0
            continue
        if state == 0.0:
            if p.entry <= abs(zt) < p.stop:
                state = -np.sign(zt)
                entry_bar = t
        else:
            if abs(zt) <= p.exit:
                state = 0.0
            elif abs(zt) >= p.stop:
                state = 0.0
                waiting = True
            elif t - entry_bar >= p.time_stop_bars:
                state = 0.0
        sig[t] = state
    return sig


def run_vectorised(
    spread: pd.Series, hedge, x: pd.Series, y: pd.Series,
    cfg: dict, cost: CostModel, capital: float, half_life: float, meta: dict,
) -> BacktestOutcome:
    p = params_from(cfg, meta, half_life, int(meta.get("z_window", 30)))
    z = rolling_z(spread, p.z_window, p.spread_is_z).values
    sig = _signal_states(z, p)
    h = np.asarray(hedge.values if hasattr(hedge, "values") else np.full(len(spread), float(hedge)), dtype=float)
    rx, ry = _ret_arrays(x, y)
    wy, wx = dollar_weights(x.values.astype(float), y.values.astype(float), h)
    # Signal at close t executes at close t+1: held[t] = sig[t-1].
    held = np.concatenate([[0.0], sig[:-1]])
    cpu = _cost_series(cost, wy, wx)
    d_pos = np.abs(np.diff(held, prepend=0.0))
    cost_t = np.where(np.isfinite(cost_t := d_pos * cpu), cost_t, 0.0)
    # Return of day t is earned by the position held over (t-1, t], with the
    # weights known at the close of day t-1.
    move = np.zeros(len(sig))
    # The x leg carries the sign of the hedge: spread = y - h*x, so a negative hedge is a long x leg.
    s_h = np.sign(h)
    move[1:] = wy[:-1] * ry[1:] - s_h[:-1] * wx[:-1] * rx[1:]
    move = np.where(np.isfinite(move), move, 0.0)
    # Gross return of day t = position held over (t-1, t] times the move on day t.
    gross_t = np.concatenate([[0.0], held[:-1] * move[1:]])
    ret_t = gross_t - cost_t
    equity = np.cumprod(1.0 + ret_t)
    trades = _trades_from(held, z, spread.index, ret_t)
    return BacktestOutcome(
        equity=pd.Series(equity, index=spread.index),
        returns=pd.Series(ret_t, index=spread.index),
        positions=pd.Series(held, index=spread.index),
        z=pd.Series(z, index=spread.index),
        hedge=pd.Series(h, index=spread.index),
        turnover=pd.Series(d_pos, index=spread.index),
        trades=trades,
        total_cost=float(cost_t.sum()),
        n_trades=len(trades),
        gross=pd.Series(gross_t, index=spread.index),
        move=pd.Series(move, index=spread.index),
    )


def _trades_from(held: np.ndarray, z: np.ndarray, idx, ret_net: np.ndarray) -> list[Trade]:
    """Turn the held-position path into trade records (one per round trip).

    A trade is open while held != 0. Its PnL is the sum of the net returns
    earned while it was open.
    """
    trades: list[Trade] = []
    open_t = None
    side = 0.0
    pnl = 0.0
    for t in range(len(held)):
        if open_t is None and held[t] != 0.0:
            open_t, side, pnl = t, np.sign(held[t]), 0.0
        if open_t is not None:
            pnl += ret_net[t]
        if open_t is not None and held[t] == 0.0:
            trades.append(Trade(
                side=int(side), signal_date=idx[max(open_t - 1, 0)],
                entry_date=idx[open_t], exit_date=idx[t],
                entry_z=float(z[open_t - 1]) if open_t > 0 and np.isfinite(z[open_t - 1]) else 0.0,
                exit_z=float(z[t - 1]) if np.isfinite(z[t - 1]) else 0.0,
                pnl=float(pnl), reason="exit",
            ))
            open_t = None
    return trades


# --------------------------------------------------------------------------
# Engine 2: event-driven (independent code path, bar by bar)
# --------------------------------------------------------------------------

class EventSimulator:
    """Bar-by-bar simulator with its own state. Deliberately does not reuse
    _signal_states or the array PnL code above."""

    def __init__(self, p: EngineParams, cost: CostModel, capital: float, idx) -> None:
        self.p = p
        self.cost = cost
        self.capital = capital
        self.idx = idx

    def run(self, z, hedge, rx, ry, wy, wx) -> BacktestOutcome:
        n = len(z)
        h_arr = np.asarray(hedge.values if hasattr(hedge, "values") else hedge, dtype=float)
        if h_arr.ndim == 0:
            h_arr = np.full(n, float(h_arr))
        s_h = np.sign(h_arr)
        equity = np.ones(n)
        ret = np.zeros(n)
        cost_arr = np.zeros(n)
        held_arr = np.zeros(n)
        move_arr = np.zeros(n)
        turn = np.zeros(n)
        trades: list[Trade] = []
        pending = 0.0            # order placed at close t-1, filled at close t
        pos = 0.0                # position held after the fill
        sig_state = 0.0          # signal state machine
        entry_bar = 0
        waiting = False
        open_trade = None
        for t in range(n):
            # 1. Fill the order queued at the previous close, at this close.
            if t > 0:
                fill_delta = pending - pos
                pos_prev = pos
                pos = pending
                held_arr[t] = pos
                if abs(fill_delta) > 1e-12 and np.isfinite(wy[t]) and np.isfinite(wx[t]):
                    cost_arr[t] = abs(fill_delta) * self.cost.rebalance_cost(wy[t], wx[t])
                    turn[t] = abs(fill_delta)
                # Book the return for bar t using the position held over (t-1, t]
                # and the weights known at the previous close.
                if np.isfinite(ry[t]) and np.isfinite(rx[t]) and np.isfinite(wy[t - 1]) and np.isfinite(wx[t - 1]):
                    move_arr[t] = wy[t - 1] * ry[t] - s_h[t - 1] * wx[t - 1] * rx[t]
                    ret[t] = pos_prev * move_arr[t]
                if pos != 0.0 and pos_prev == 0.0:
                    open_trade = {"side": np.sign(pos), "entry_bar": t, "pnl": 0.0}
                if open_trade is not None:
                    open_trade["pnl"] += ret[t] - cost_arr[t]
                if pos == 0.0 and pos_prev != 0.0 and open_trade is not None:
                    trades.append(Trade(
                        side=int(open_trade["side"]),
                        signal_date=self.idx[max(open_trade["entry_bar"] - 1, 0)],
                        entry_date=self.idx[open_trade["entry_bar"]],
                        exit_date=self.idx[t],
                        entry_z=float(z[open_trade["entry_bar"] - 1]) if open_trade["entry_bar"] > 0 else 0.0,
                        exit_z=float(z[t - 1]) if np.isfinite(z[t - 1]) else 0.0,
                        pnl=float(open_trade["pnl"]), reason="exit",
                    ))
                    open_trade = None
            elif t == 0:
                # no trading on the first bar
                held_arr[0] = 0.0
            equity[t] = equity[t - 1] * (1.0 + ret[t] - cost_arr[t]) if t > 0 else 1.0
            # 2. Decide the signal at this close (uses z[t] only) and queue it.
            zt = z[t]
            if not np.isfinite(zt):
                pending = sig_state
                continue
            if waiting:
                if abs(zt) < self.p.wait_z:
                    waiting = False
                pending = 0.0
                sig_state = 0.0
                continue
            if sig_state == 0.0:
                if self.p.entry <= abs(zt) < self.p.stop:
                    sig_state = -np.sign(zt)
                    entry_bar = t
            else:
                if abs(zt) <= self.p.exit:
                    sig_state = 0.0
                elif abs(zt) >= self.p.stop:
                    sig_state = 0.0
                    waiting = True
                elif t - entry_bar >= self.p.time_stop_bars:
                    sig_state = 0.0
            pending = sig_state
        # Any position still open at the end is closed by the caller
        # (walk-forward forced exit), so we only report the path here.
        eq = pd.Series(equity, index=self.idx)
        return BacktestOutcome(
            equity=eq,
            returns=pd.Series(ret - cost_arr, index=self.idx),
            positions=pd.Series(held_arr, index=self.idx),
            z=pd.Series(z, index=self.idx),
            hedge=pd.Series(hedge, index=self.idx),
            turnover=pd.Series(turn, index=self.idx),
            trades=trades,
            total_cost=float(cost_arr.sum()),
            n_trades=len(trades),
            gross=pd.Series(ret, index=self.idx),
            move=pd.Series(move_arr, index=self.idx),
        )


def run_event(
    spread: pd.Series, hedge, x: pd.Series, y: pd.Series,
    cfg: dict, cost: CostModel, capital: float, half_life: float, meta: dict,
) -> BacktestOutcome:
    p = params_from(cfg, meta, half_life, int(meta.get("z_window", 30)))
    z = rolling_z(spread, p.z_window, p.spread_is_z).values
    h = np.asarray(hedge.values if hasattr(hedge, "values") else np.full(len(spread), float(hedge)), dtype=float)
    rx, ry = _ret_arrays(x, y)
    wy, wx = dollar_weights(x.values.astype(float), y.values.astype(float), h)
    sim = EventSimulator(p, cost, capital, spread.index)
    return sim.run(z, h, rx, ry, wy, wx)
