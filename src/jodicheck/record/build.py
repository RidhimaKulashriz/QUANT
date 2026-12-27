"""Build and seal today's record.

Run with:  python -m jodicheck.record.build
Needs JODICHECK_RECORD_KEY in the environment (GitHub Secret in the Action).
"""

from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

from .._metadata import RULE_VERSION
from ..backtest.walkforward import pick_pairs
from ..config import load_config
from ..data.store import PriceStore
from ..health import health_label
from ..study import load_study_panel
from .sealed import append_record, key_from_env, make_record, read_chain


def todays_pairs(panel, sector_of, cfg) -> list[dict]:
    """Pairs chosen on the last 504 days, with today's gap z and health label.

    The gap z uses the same window the selection used: mean and sd of the spread
    over the last 504 days, with the hedge ratio from that window.
    """

    from ..backtest.engine import rolling_z
    from ..backtest.walkforward import _z_window_for
    from ..stats.cointegration import engle_granger
    from ..stats.halflife import half_life_ols

    train = panel.iloc[-cfg["backtest"]["train_days"]:]
    chosen, _ = pick_pairs(train, sector_of, cfg)
    out = []
    for c in chosen:
        x, y = train[c.x].dropna(), train[c.y].dropna()
        common = x.index.intersection(y.index)
        eg = engle_granger(y.loc[common], x.loc[common])
        sp = eg.spread
        # Same z the engine uses: rolling window from the half-life, not the full training window.
        win = _z_window_for(half_life_ols(sp), cfg)
        z = float(rolling_z(sp, win, False).iloc[-1])
        entry = cfg["backtest"]["z_entry"]
        state = "above normal" if z >= entry else ("below normal" if z <= -entry else "within normal range")
        hl = health_label(panel[c.x], panel[c.y])
        out.append({"x": c.x, "y": c.y, "sector": c.sector, "z": round(z, 4),
                    "state": state, "health": hl.label, "health_points": hl.points,
                    "hedge": round(float(eg.hedge_ratio), 6)})
    return out


def main() -> None:
    cfg = load_config().raw
    key = key_from_env()
    if not key:
        print("JODICHECK_RECORD_KEY is not set. Nothing was written.", file=sys.stderr)
        sys.exit(2)
    panel, sector_of, _ = load_study_panel(cfg)
    chain_dir = Path("record_chain")
    chain = read_chain(chain_dir)
    data_date = str(panel.index[-1].date())
    today = date.today().isoformat()
    if chain and chain[-1]["date"] == today:
        print("Today is already sealed. Not overwriting.")
        return
    store = PriceStore(cfg["data"]["cache_db"])
    checksum = store.checksum()
    store.close()
    pairs = todays_pairs(panel, sector_of, cfg)
    prev = chain[-1]["record_sha256"] if chain else "0" * 64
    rec = make_record(date=today, data_date=data_date, data_checksum=checksum,
                      rule_version=RULE_VERSION, pairs=pairs, prev_hash=prev)
    line = append_record(chain_dir, rec, key)
    print("sealed", today, line["record_sha256"])


if __name__ == "__main__":
    main()
