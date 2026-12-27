"""Run the full study on the stored prices.

Run with:  python -m jodicheck.study

Steps:
1. Load prices, drop stocks with flagged corporate-action moves.
2. Split: development = all but the last 252 days; holdout = last 252 days.
3. Run the six methods on development windows. Log every trial.
4. Cost sweep (0x, 1x, 2x, 3x the default costs) and break-even multiplier.
5. Luck tests on development results.
6. Run the holdout ONCE. A lock file stops a second run.
Writes JSON and Markdown into results/.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd

from . import luck
from .backtest.walkforward import make_windows_anchored, run_portfolio
from .config import load_config
from .costs import CostModel
from .data.store import PriceStore
from .metrics import summary
from .strategies.registry import METHODS

RESULTS = Path("results")
HOLDOUT_DAYS = 252


def load_study_panel(cfg: dict) -> tuple[pd.DataFrame, dict[str, str], list[str]]:
    store = PriceStore(cfg["data"]["cache_db"])
    panel = store.load_panel()
    store.close()
    fetch = json.loads(Path("results/fetch_log.json").read_text())
    flagged = sorted(fetch.get("possible_splits", {}).keys())
    panel = panel.drop(columns=[c for c in flagged if c in panel.columns])
    manual = list(cfg["data"].get("manual_exclude", {}))
    panel = panel.drop(columns=[c for c in manual if c in panel.columns])
    flagged = sorted(set(flagged) | set(manual))
    sector_of = {t: s for t, s in fetch["sector_of"].items() if t in panel.columns}
    sector_of = {t: s for t, s in sector_of.items() if s != "index"}
    return panel, sector_of, flagged


def market_ret(panel: pd.DataFrame, returns: pd.Series) -> pd.Series:
    """Nifty 50 daily returns on the same days as the strategy returns."""
    if "^NSEI" not in panel.columns:
        return pd.Series(dtype=float)
    return panel["^NSEI"].pct_change().reindex(returns.index)


def costs_scaled(cfg: dict, mult: float) -> CostModel:
    base = cfg["costs"]
    fields = {k: float(v) for k, v in base.items() if k in CostModel.__dataclass_fields__ and k != "futures_lot_size"}
    fields = {k: v * mult for k, v in fields.items()}
    return CostModel(**fields, futures_lot_size=int(base.get("futures_lot_size", 0)))


def with_entry_stop(cfg: dict, entry: float, stop: float) -> dict:
    c = json.loads(json.dumps(cfg))
    c["backtest"]["z_entry"] = entry
    c["backtest"]["z_stop"] = stop
    return c


def _jsonable(o):
    """JSON fallback: numpy numbers become floats, dates become text."""
    if hasattr(o, "item"):
        return o.item()
    return str(o)


def main() -> None:
    cfg = load_config().raw
    RESULTS.mkdir(exist_ok=True)
    panel, sector_of, flagged = load_study_panel(cfg)
    cost = CostModel(**{k: float(v) for k, v in cfg["costs"].items()
                        if k in CostModel.__dataclass_fields__ and k != "futures_lot_size"},
                     futures_lot_size=int(cfg["costs"]["futures_lot_size"]))
    bt = cfg["backtest"]
    windows = make_windows_anchored(panel.index, bt["train_days"], bt["test_days"])
    holdout_start = panel.index[-HOLDOUT_DAYS]
    dev_windows = [w for w in windows if w.test_end < holdout_start]
    hold_windows = [w for w in windows if w.test_start >= holdout_start]
    print(f"stocks used: {panel.shape[1]} (flagged and dropped: {flagged})")
    print(f"dev windows: {len(dev_windows)}  holdout windows: {len(hold_windows)}")
    cache: dict = {}
    trials_path = RESULTS / "trials.jsonl"
    trials_path.write_text("")  # a fresh log for this run; every trial is appended below

    def log_trial(**kw):
        with trials_path.open("a") as f:
            f.write(json.dumps({**kw, "logged_at": datetime.now(UTC).isoformat()}, default=str) + "\n")

    # --- 1. Six methods, default settings, development period -----------
    dev = {}
    null_samples: dict[str, object] = {}
    for name in METHODS:
        out = run_portfolio(panel, sector_of, cfg, name, cost, windows=dev_windows, selection_cache=cache)
        m = summary(out["returns"], market=market_ret(panel, out["returns"]), turnover=out["turnover"],
                    n_trades=out["n_trades"], holding_days=out["avg_holding_days"])
        dev[name] = out
        log_trial(stage="dev", method=name, entry=bt["z_entry"], stop=bt["z_stop"],
                  sharpe=m["sharpe"], net_return=float((1 + out["returns"]).prod() - 1))
        print(name, "dev sharpe", round(m["sharpe"], 3), "trades", out["n_trades"])

    # --- 2. Settings grid for the Engle-Granger method (display + trial count)
    grid_entries, grid_stops = [1.5, 2.0, 2.5], [3.0, 4.0, 5.0]
    heat = {}
    for e in grid_entries:
        for s_ in grid_stops:
            c2 = with_entry_stop(cfg, e, s_)
            out = run_portfolio(panel, sector_of, c2, "engle_granger", cost,
                                windows=dev_windows, selection_cache=cache)
            sh = summary(out["returns"], n_trades=out["n_trades"])["sharpe"]
            heat[(e, s_)] = sh
            dev[f"eg_e{e}_s{s_}"] = out
            log_trial(stage="grid_dev", method="engle_granger", entry=e, stop=s_, sharpe=sh,
                      net_return=float((1 + out["returns"]).prod() - 1))

    # --- 3. Cost sweep on development --------------------------------------
    sweep = {}
    for name in METHODS:
        sweep[name] = {}
        for mult in [0.0, 1.0, 2.0, 3.0]:
            out = run_portfolio(panel, sector_of, cfg, name, costs_scaled(cfg, mult),
                                windows=dev_windows, selection_cache=cache)
            sweep[name][mult] = float((1 + out["returns"]).prod() - 1)
            if mult == 0.0:
                sweep[name]["gross_sharpe"] = summary(out["returns"])["sharpe"]
        print("cost sweep", name, {k: round(v, 4) for k, v in sweep[name].items() if k != "gross_sharpe"})

    # --- 4. Luck tests (development only) ------------------------------------
    n_trials = len([1 for _ in open(trials_path)])
    names = list(METHODS)
    ret_mat = np.column_stack([dev[n]["returns"].values for n in names] +
                              [dev[k]["returns"].values for k in dev if k.startswith("eg_e")])
    # The Deflated Sharpe works in DAILY Sharpe units, so convert the annual values.
    trial_sh = np.array([summary(dev[n]["returns"])["sharpe"] for n in names] +
                        [summary(dev[k]["returns"])["sharpe"] for k in dev if k.startswith("eg_e")]) / np.sqrt(252)
    luck_res = {}
    for n in names:
        r = dev[n]["returns"]
        boot = luck.block_bootstrap_sharpe_ci(r.values, n_paths=1000, block=cfg["luck"]["bootstrap_block_days"], seed=0)
        dsr = luck.deflated_sharpe(r.values, n_trials=n_trials, trial_sharpes=trial_sh)
        timing = luck.random_timing_pvalue(dev[n]["timing_inputs"], n_shifts=cfg["luck"]["random_timing_shifts"], seed=0)
        null_samples[n] = timing.pop("null")
        luck_res[n] = {"bootstrap": boot, "deflated_sharpe": dsr, "random_timing": timing}
        print("luck", n, round(boot["sharpe_ann"], 3), "DSR", round(dsr["dsr_probability"], 3),
              "timing p", round(timing["p_value"], 4))
    base = dev["distance"]["returns"]
    loss = np.column_stack([dev[n]["returns"].values - base.values for n in names if n != "distance"])
    spa = luck.spa_pvalue(loss, n_boot=1000, block=21, seed=0)
    pbo = luck.pbo_cscv(ret_mat, n_splits=cfg["luck"]["cscv_splits"])
    print("SPA vs distance", spa, "PBO", pbo)

    # --- 5. Holdout: run ONCE ----------------------------------------------
    lock = RESULTS / "void" / "holdout_run1_VOID.json"
    if lock.exists():
        print("Holdout already run. Result is in", lock, "- not re-running.")
        holdout = json.loads(lock.read_text())
        note = RESULTS / "holdout_void_note.json"
        if note.exists():
            holdout["status"] = json.loads(note.read_text())["status"]   # "void": see the note
    else:
        holdout = {"status": "valid", "run_at_utc": datetime.now(UTC).isoformat(),
                   "period": [str(panel.index[-HOLDOUT_DAYS].date()), str(panel.index[-1].date())],
                   "methods": {}}
        for name in METHODS:
            out = run_portfolio(panel, sector_of, cfg, name, cost, windows=hold_windows,
                                selection_cache=cache)
            m = summary(out["returns"], market=market_ret(panel, out["returns"]),
                        turnover=out["turnover"], n_trades=out["n_trades"],
                        holding_days=out["avg_holding_days"])
            holdout["methods"][name] = {"summary": m, "total_cost": out["total_cost"],
                                        "net_return": float((1 + out["returns"]).prod() - 1)}
        lock.write_text(json.dumps(holdout, indent=2, default=_jsonable))
        print("holdout run once and locked")

    out_json = {
        "panel": {"stocks": list(panel.columns), "flagged_dropped": flagged,
                  "first": str(panel.index[0].date()), "last": str(panel.index[-1].date()),
                  "dev_windows": len(dev_windows), "holdout_windows": len(hold_windows)},
        "dev_summary": {n: summary(dev[n]["returns"], market=market_ret(panel, dev[n]["returns"]),
                                   turnover=dev[n]["turnover"], n_trades=dev[n]["n_trades"],
                                   holding_days=dev[n]["avg_holding_days"]) for n in names},
        "dev_selected_pairs_per_window": {n: dev[n]["window_log"] for n in ["distance"]},
        "cost_sweep": sweep,
        "eg_grid_sharpe": {f"entry={e},stop={s}": v for (e, s), v in heat.items()},
        "luck": luck_res, "spa_vs_distance": spa, "pbo": pbo, "n_trials_logged": n_trials,
        "holdout": holdout,
    }
    (RESULTS / "study.json").write_text(json.dumps(out_json, indent=2, default=_jsonable))
    # Series for the charts (chart script reads these; nothing is recomputed there).
    pd.DataFrame({n: dev[n]["returns"] for n in names}).rename_axis("date").to_csv(RESULTS / "dev_returns.csv")
    pd.DataFrame({"method": [m for m, v in null_samples.items() for _ in v],
                  "null_gross_pnl": [x for v in null_samples.values() for x in np.asarray(v)]}
                 ).to_csv(RESULTS / "timing_null.csv", index=False)
    print("wrote results/study.json")


if __name__ == "__main__":
    main()
