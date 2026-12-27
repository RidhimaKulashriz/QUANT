"""Regression tests for the audit fixes. Each test failed before its fix.

Covered: PCA seeing the index, forced window-end trades not being counted,
record z-score differing from the engine's z, undetected chain truncation,
the health warning claiming skill it does not have, and copula density maths.
"""

import numpy as np
import pandas as pd
import pytest

from jodicheck.config import load_config
from jodicheck.costs import CostModel
from jodicheck.data.synthetic import make_dataset

CFG = load_config().raw
COST = CostModel.from_config(CFG["costs"]) if hasattr(CostModel, "from_config") else CostModel(**CFG["costs"])


# ---------------------------------------------------------------- PCA and the index

def test_pca_basket_never_contains_the_index(monkeypatch):
    from jodicheck.backtest import walkforward as wf
    from jodicheck.strategies import pca as pca_mod

    panel = make_dataset(seed=7, n_pairs=2, n=900)
    # The real panel carries the Nifty column. The synthetic one does not, so add it.
    panel["^NSEI"] = panel.mean(axis=1)
    seen = []
    real_fit = pca_mod._fit_pca

    def spy(rt, k):
        seen.append(list(rt.columns))
        return real_fit(rt, k)

    monkeypatch.setattr(pca_mod, "_fit_pca", spy)
    sector_of = {c: "syn" for c in panel.columns if c != "^NSEI"}
    windows = wf.make_windows(panel.index, 504, 126, 126)[:1]
    wf.run_portfolio(panel, sector_of, CFG, "pca", COST, windows=windows)
    assert seen, "PCA was never fitted, so the test checked nothing"
    for cols in seen:
        assert "^NSEI" not in cols


# ---------------------------------------------------------------- forced trades

def _flat_prices(n):
    return pd.Series(np.full(n, 100.0)), pd.Series(np.full(n, 100.0))


def test_open_position_at_window_end_is_a_counted_trade():
    from jodicheck.backtest import walkforward as wf
    from jodicheck.backtest.engine import run_vectorised

    n = 30
    x, y = _flat_prices(n)
    x.index = y.index = pd.bdate_range("2020-01-01", periods=n)
    z = np.zeros(n)
    z[5:] = -2.5                       # enter long spread at close 5, never exit
    spread = pd.Series(z, index=x.index)
    meta = {"spread_is_z": True, "z_window": 30}
    out = run_vectorised(spread, 1.0, x, y, CFG, COST, 1.0, 10.0, meta)
    wf._force_close(out, COST, 0.5, 0.5)
    assert len(out.trades) == 1, "the forced window-end exit must appear as a trade"
    assert out.trades[0].reason == "forced_window_end"
    assert out.n_trades == 1


# ---------------------------------------------------------------- record vs engine z

def test_record_gap_z_is_the_engines_rolling_z():
    from jodicheck.backtest.engine import rolling_z
    from jodicheck.backtest.walkforward import _z_window_for
    from jodicheck.record import build
    from jodicheck.stats.cointegration import engle_granger
    from jodicheck.stats.halflife import half_life_ols

    panel = make_dataset(seed=7, n_pairs=4, n=1500)
    sector_of = {c: "syn" for c in panel.columns}
    pairs = build.todays_pairs(panel, sector_of, CFG)
    assert pairs, "need at least one pair to test"
    p = pairs[0]
    train = panel.iloc[-CFG["backtest"]["train_days"]:]
    eg = engle_granger(train[p["y"]].dropna(), train[p["x"]].dropna())
    hl = half_life_ols(eg.spread)
    win = _z_window_for(hl, CFG)
    engine_z = float(rolling_z(eg.spread, win, False).iloc[-1])
    assert p["z"] == pytest.approx(engine_z, abs=1e-3)


# ---------------------------------------------------------------- truncation

def test_chain_truncation_is_detected(tmp_path):
    from jodicheck.record.sealed import append_record, make_record, new_key, read_chain, verify_head

    key = new_key()
    prev = "0" * 64
    for d in ["2026-12-21", "2026-12-22", "2026-12-23"]:
        rec = make_record(date=d, data_date=d, data_checksum="c" * 64, rule_version="1.0.0",
                          pairs=[], prev_hash=prev)
        line = append_record(tmp_path, rec, key)
        prev = line["record_sha256"]
    assert verify_head(tmp_path) == []
    # Drop the last record from the public chain, as a truncation would.
    pub = tmp_path / "public" / "chain.jsonl"
    lines = pub.read_text().splitlines()
    pub.write_text("\n".join(lines[:-1]) + "\n")
    assert len(read_chain(tmp_path)) == 2
    assert verify_head(tmp_path) != [], "a truncated chain must not verify against its head"


# ---------------------------------------------------------------- health warning

def test_warning_with_no_skill_is_not_reported_as_skill():
    from jodicheck.health_test import warning_lift

    rng = np.random.default_rng(0)
    broke = rng.random(4000) < 0.9          # most pairs break in this sample
    warn = rng.random(4000) < 0.5           # warnings independent of breaks
    res = warning_lift(warn, broke)
    assert res["base_rate"] == pytest.approx(broke.mean())
    assert abs(res["lift"] - 1.0) < 0.05
    assert res["has_skill"] is False


def test_warning_that_predicts_breaks_is_reported_as_skill():
    from jodicheck.health_test import warning_lift

    rng = np.random.default_rng(1)
    broke = rng.random(4000) < 0.3
    warn = np.where(broke, rng.random(4000) < 0.95, rng.random(4000) < 0.05)
    res = warning_lift(warn, broke)
    assert res["has_skill"] is True
    assert res["lift"] > 2.0


# ---------------------------------------------------------------- copula density maths

@pytest.mark.parametrize("theta", [1.5, 2.0, 4.0])
def test_gumbel_density_integrates_to_one_and_matches_cdf(theta):
    from jodicheck.strategies.copula import gumbel_cdf, gumbel_density

    g = (np.arange(400) + 0.5) / 400
    U, V = np.meshgrid(g, g, indexing="ij")
    dens = gumbel_density(U, V, theta)
    assert np.all(np.isfinite(dens)) and np.all(dens >= 0)
    assert dens.mean() == pytest.approx(1.0, abs=2e-2)      # integral over the unit square
    # The density must be the mixed derivative of the CDF.
    h = 1e-5
    for u, v in [(0.3, 0.6), (0.8, 0.2), (0.5, 0.5)]:
        num = (gumbel_cdf(u + h, v + h, theta) - gumbel_cdf(u + h, v - h, theta)
               - gumbel_cdf(u - h, v + h, theta) + gumbel_cdf(u - h, v - h, theta)) / (4 * h * h)
        assert gumbel_density(u, v, theta) == pytest.approx(num, rel=1e-3)


@pytest.mark.parametrize("nu,rho", [(4, 0.3), (10, -0.5)])
def test_student_t_density_integrates_to_one(nu, rho):
    from jodicheck.strategies.copula import student_t_density

    g = (np.arange(400) + 0.5) / 400
    U, V = np.meshgrid(g, g, indexing="ij")
    dens = student_t_density(U, V, rho, nu)
    assert dens.mean() == pytest.approx(1.0, abs=2e-2)


# ---------------------------------------------------------------- SPA sanity

def test_spa_rejects_nothing_for_clearly_bad_methods_and_accepts_good_ones():
    from jodicheck.luck import spa_pvalue

    rng = np.random.default_rng(5)
    T = 1500
    bench = rng.normal(0, 0.01, T)
    bad = bench - 0.002 + rng.normal(0, 0.005, T)     # clearly worse than benchmark
    good = bench + 0.002 + rng.normal(0, 0.005, T)    # clearly better
    # spa_pvalue takes method-minus-benchmark differences, not raw returns.
    p_bad = spa_pvalue(np.column_stack([bad - bench]), n_boot=300)["p_value"]
    p_good = spa_pvalue(np.column_stack([good - bench]), n_boot=300)["p_value"]
    assert p_bad > 0.05   # not rejected (the recentring rule gives about 0.5 here, see STATUS.md)
    assert p_good < 0.05


# ---------------------------------------------------------------- fresh clone

def test_missing_price_database_gives_a_clear_message(tmp_path):
    from jodicheck.data.store import NoPriceData, PriceStore

    store = PriceStore(tmp_path / "empty.duckdb")
    with pytest.raises(NoPriceData, match="jodicheck.data.fetch"):
        store.load_panel()
    store.close()
