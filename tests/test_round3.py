"""Round-3 regression tests. Each one was written to fail before its fix.

1. SPA: a good and a bad method together; mu_c rule without demeaning.
2. Kalman: smoother matches a brute-force Gaussian posterior (means, covariances,
   lag-one covariances); filter state carries from training into the test window.
3. Copula: Gumbel h-function equals the derivative of the Gumbel CDF.
4. Chain: an emptied chain with a head anchor fails (verify.py and the app page).
5. OU: sigma used for z is the stationary sd; cost is converted into z units.
6. Hedge sign: the move equals the spread change over gross notional, for negative hedges.
7. Multiple testing: Benjamini-Hochberg runs over every pair tested, not the survivors.
"""

import os
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from jodicheck.config import load_config

CFG = load_config().raw


# ---------------------------------------------------------------- 1. SPA

def test_spa_good_and_bad_method_together():
    from jodicheck.luck import spa_pvalue

    rng = np.random.default_rng(5)
    T = 1500
    bench = rng.normal(0, 0.01, T)
    bad = bench - 0.002 + rng.normal(0, 0.005, T)
    good = bench + 0.002 + rng.normal(0, 0.005, T)
    # Inputs are method-minus-benchmark differences.
    both = np.column_stack([bad - bench, good - bench])
    assert spa_pvalue(both, n_boot=400)["p_value"] < 0.05, "a good method must not be hidden by a bad one"
    # A clearly worse method must not be rejected. Under the specified recentring its
    # p-value is about 0.5, not 1.0 (see STATUS.md), so the test asserts "not rejected".
    assert spa_pvalue(np.column_stack([bad - bench]), n_boot=400)["p_value"] > 0.05
    assert spa_pvalue(np.column_stack([good - bench]), n_boot=400)["p_value"] < 0.05


def test_spa_noise_is_not_rejected():
    from jodicheck.luck import spa_pvalue

    rng = np.random.default_rng(9)
    noise = rng.normal(0, 0.01, (1500, 3))
    assert spa_pvalue(noise, n_boot=400)["p_value"] > 0.2


# ---------------------------------------------------------------- 2. Kalman

def _brute_force_posterior(xs, ys, x0, P0, Q, R):
    """Exact Gaussian posterior of the state path s_0..s_{T-1} given all y.

    Model (same as the filter): s_{-1} ~ N(x0, P0); s_t = s_{t-1} + w_t, w ~ N(0, Q);
    y_t = H_t s_t + v_t with H_t = [x_t, 1] and v ~ N(0, R).
    """
    T = len(xs)
    k = 2
    # Prior covariance of the stacked path.
    Sig0 = np.zeros((k * T, k * T))
    for t in range(T):
        for u in range(T):
            Sig0[k * t:k * t + k, k * u:k * u + k] = P0 + (min(t, u) + 1) * Q
    m0 = np.tile(x0.reshape(-1), T)
    Hbig = np.zeros((T, k * T))
    for t in range(T):
        Hbig[t, k * t:k * t + k] = [xs[t], 1.0]
    Rinv = 1.0 / R[0, 0]
    prec = np.linalg.inv(Sig0) + Hbig.T @ Hbig * Rinv
    cov = np.linalg.inv(prec)
    mean = cov @ (np.linalg.solve(Sig0, m0) + Hbig.T @ ys * Rinv)
    return mean.reshape(T, k), cov


def test_kalman_smoother_matches_brute_force_posterior():
    from jodicheck.strategies.kalman import _KalmanHedge

    rng = np.random.default_rng(2)
    T = 12
    xs = np.cumsum(rng.normal(0, 1, T)) + 50.0
    ys = 0.8 * xs + 3.0 + rng.normal(0, 0.5, T)
    kf = _KalmanHedge()
    kf.Q = np.diag([1e-3, 1e-2])
    kf.R = np.array([[0.25]])
    kf.x = np.array([[0.5], [0.0]])
    kf.P = np.eye(2) * 2.0
    xf, Pf, xp, Pp, _, _ = kf._filter(xs, ys)
    xsm, Psm, Pcross = kf._smooth(xf, Pf, xp, Pp)
    mean, cov = _brute_force_posterior(xs, ys, kf.x, kf.P, kf.Q, kf.R)
    for t in range(T):
        assert np.allclose(xsm[t].reshape(-1), mean[t], atol=1e-8), f"smoothed mean at {t}"
        assert np.allclose(Psm[t], cov[2 * t:2 * t + 2, 2 * t:2 * t + 2], atol=1e-8), f"smoothed cov at {t}"
    for t in range(1, T):
        lag = cov[2 * t:2 * t + 2, 2 * (t - 1):2 * (t - 1) + 2]
        assert np.allclose(Pcross[t], lag, atol=1e-8), f"lag-one cov at {t}"


def test_kalman_state_carries_from_training_into_test_window():
    from jodicheck.strategies.kalman import KalmanMethod, _KalmanHedge

    rng = np.random.default_rng(4)
    n = 260
    x = pd.Series(np.cumsum(rng.normal(0, 1, n)) + 80.0)
    y = pd.Series(0.6 * x.values + 5.0 + rng.normal(0, 0.8, n))
    tr, te = slice(0, 200), slice(200, n)
    m = KalmanMethod().fit(x.iloc[tr], y.iloc[tr])
    res = m.generate(x.iloc[tr], y.iloc[tr], x.iloc[te], y.iloc[te])
    got = np.asarray(res.hedge.values if hasattr(res.hedge, "values") else res.hedge, float)
    # Reference: one causal pass over train then test, with the same fitted Q and R,
    # starting from the same initial state as the EM fit.
    kf = _KalmanHedge()
    kf.Q, kf.R = m._kf.Q.copy(), m._kf.R.copy()
    xs_tr, ys_tr = x.iloc[tr].values, y.iloc[tr].values
    beta, *_ = np.linalg.lstsq(np.vstack([xs_tr, np.ones_like(xs_tr)]).T, ys_tr, rcond=None)
    kf.x = np.array([[beta[0]], [beta[1]]])
    kf.P = np.eye(2) * 1.0
    for xv, yv in zip(xs_tr, ys_tr):
        kf.step(yv, xv)
    ref = []
    for xv, yv in zip(x.iloc[te].values, y.iloc[te].values):
        h, _ = kf.step(yv, xv)
        ref.append(h)
    assert np.allclose(got[:20], np.array(ref)[:20], atol=1e-6), "test window must continue the training state"


# ---------------------------------------------------------------- 3. Copula h-function

@pytest.mark.parametrize("theta", [1.3, 2.0, 3.5])
def test_gumbel_h_function_is_the_u_derivative_of_the_cdf(theta):
    from jodicheck.strategies.copula import _h_function, gumbel_cdf

    h = 1e-6
    for u, v in [(0.25, 0.6), (0.7, 0.3), (0.5, 0.9)]:
        num = (gumbel_cdf(u + h, v, theta) - gumbel_cdf(u - h, v, theta)) / (2 * h)
        got = float(_h_function("gumbel", {"theta": theta}, np.array([u]), np.array([v]))[0])
        assert got == pytest.approx(num, rel=1e-5), f"h(v|u) at u={u}, v={v}"


# ---------------------------------------------------------------- 4. Chain head on an emptied chain

def _make_chain(d, n=3):
    from jodicheck.record.sealed import GENESIS, append_record, make_record, new_key

    key = new_key()
    prev = GENESIS
    for i in range(n):
        rec = make_record(date=f"2026-12-{21 + i:02d}", data_date="2026-12-18", data_checksum="c" * 64,
                          rule_version="1.0.0", pairs=[], prev_hash=prev)
        prev = append_record(d, rec, key)["record_sha256"]
    return key


def test_verify_script_fails_on_emptied_chain_with_head(tmp_path):
    import subprocess
    import sys

    key = _make_chain(tmp_path)
    (tmp_path / "public" / "chain.jsonl").write_text("")   # emptied, head.json still there
    root = Path(__file__).resolve().parent.parent
    out = subprocess.run([sys.executable, str(root / "verify.py"), str(tmp_path), "--key", key],
                         capture_output=True, text=True)
    assert out.returncode != 0, out.stdout + out.stderr


def test_chain_status_reports_head_problem_for_emptied_chain(tmp_path):
    from jodicheck.record.sealed import chain_status

    _make_chain(tmp_path)
    (tmp_path / "public" / "chain.jsonl").write_text("")
    st = chain_status(tmp_path)
    assert st["ok"] is False
    assert st["head_problems"], "the head anchor must be reported"


def test_app_verify_page_shows_head_failure_for_emptied_chain(tmp_path, monkeypatch):
    from streamlit.testing.v1 import AppTest

    _make_chain(tmp_path)
    (tmp_path / "public" / "chain.jsonl").write_text("")
    monkeypatch.setenv("JODICHECK_RECORD_DIR", str(tmp_path))
    at = AppTest.from_string(
        "import sys, os\n"
        "sys.path.insert(0, 'src')\n"
        "from jodicheck.app import main as M\n"
        "M.page_verify()\n",
        default_timeout=120,
    )
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    shown = " ".join([e.value for e in at.error] + [m.value for m in at.markdown] + [i.value for i in at.info])
    assert "head" in shown.lower() or "fail" in shown.lower(), shown


# ---------------------------------------------------------------- 5. OU units

def _ou_series(phi, n, seed, sd_innov=1.0):
    rng = np.random.default_rng(seed)
    s = np.zeros(n)
    for t in range(1, n):
        s[t] = phi * s[t - 1] + rng.normal(0, sd_innov)
    return pd.Series(s)


def test_ou_sigma_stat_is_the_stationary_sd():
    from jodicheck.stats.halflife import fit_ou

    s = _ou_series(0.95, 20000, seed=3)
    fit = fit_ou(s)
    assert fit["sigma_stat"] == pytest.approx(float(s.std()), rel=0.05)


def test_ou_cost_is_converted_into_z_units():
    from jodicheck.strategies.ornstein_uhlenbeck import ou_cost_in_z

    # 10 bp of gross notional 200 in price units, spread sd 4 price units -> 0.005 * 200 / 4 z.
    assert ou_cost_in_z(cost_fraction=0.001, notional=200.0, sigma_stat=4.0) == pytest.approx(0.05)


# ---------------------------------------------------------------- 6. Hedge sign

@pytest.mark.parametrize("hedge", [0.6, -0.6])
def test_move_is_spread_change_over_gross_notional_for_either_hedge_sign(hedge):
    from jodicheck.backtest.engine import run_vectorised
    from jodicheck.costs import CostModel

    rng = np.random.default_rng(8)
    n = 60
    idx = pd.bdate_range("2021-01-01", periods=n)
    x = pd.Series(100 + np.cumsum(rng.normal(0, 1, n)), index=idx)
    y = pd.Series(120 + np.cumsum(rng.normal(0, 1, n)), index=idx)
    spread = y - hedge * x
    z = (spread - spread.mean()) / spread.std()
    cost = CostModel(**CFG["costs"]) if isinstance(CFG["costs"], dict) else CostModel()
    out = run_vectorised(z, hedge, x, y, CFG, cost, 1.0, 10.0, {"spread_is_z": True, "z_window": 30})
    dy, dx = y.diff().values, x.diff().values
    gross = np.abs(hedge) * x.shift(1).values + y.shift(1).values
    expected = (dy - hedge * dx) / gross
    assert np.allclose(out.move.values[1:], expected[1:], atol=1e-12)


# ---------------------------------------------------------------- 7. Multiple testing

def _cand(name, p, ok):
    from jodicheck.selection import PairCandidate

    c = PairCandidate(x=name + "x", y=name + "y", sector="s", eg_p=p, johansen_ok=True,
                      hedge=1.0, half_life=10.0, adf_p_x=0, adf_p_y=0, kpss_p_x=0, kpss_p_y=0)
    c.accepted = ok
    return c


def test_bh_counts_every_pair_tested_not_only_the_survivors():
    from jodicheck.selection import accept_pairs

    # One clean pair at p = 0.01, and eight pairs that fail the hard filters at p = 0.5.
    # Benjamini-Hochberg over all nine tests does not reject p = 0.01 at FDR 0.05.
    cands = [_cand("good", 0.01, True)] + [_cand(f"bad{i}", 0.5, False) for i in range(8)]
    assert accept_pairs(cands, fdr=0.05) == []
    # With only the survivor in the family, it would have been accepted: the old bug.
    assert len(accept_pairs([_cand("good", 0.01, True)], fdr=0.05)) == 1
