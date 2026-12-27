"""E-value alarm: known answers and the false-alarm guarantee (SYNTHETIC)."""
import numpy as np

from jodicheck.tether.evalue import evalue_log_path, first_alarm, fit_ar1


def test_zero_residuals_give_known_log_e():
    # x = 0 at every step: each factor is exp(-lam^2/2), so log e_n = -n * lam^2 / 2.
    s = np.zeros(20)
    lam = 0.5
    log_e = evalue_log_path(s, phi=0.0, sigma=1.0, start=1, lam=lam)
    n = np.arange(1, len(log_e) + 1)
    assert np.allclose(log_e, -n * lam**2 / 2)


def test_large_shock_triggers_alarm():
    s = np.zeros(60)
    s[30:] = 10.0          # a huge one-step jump at day 30 (residual 10 sigma)
    log_e = evalue_log_path(s, phi=1.0, sigma=1.0, start=25)
    k = first_alarm(log_e, alpha=0.05)
    assert k is not None and 25 + k == 30


def test_ar1_fit_recovers_planted_parameters():
    rng = np.random.default_rng(2)
    s = np.zeros(50000)
    e = rng.normal(0, 0.02, len(s))
    for t in range(1, len(s)):
        s[t] = 0.9 * s[t - 1] + e[t]
    phi, sigma = fit_ar1(s)
    assert abs(phi - 0.9) < 0.01 and abs(sigma - 0.02) < 0.001


def test_false_alarm_rate_is_controlled_with_true_parameters():
    # Ville's guarantee: with known parameters the null false-alarm rate stays at or below alpha.
    # (With parameters estimated from data this does NOT hold; see scripts/tether_evalue_report.py.)
    rng = np.random.default_rng(5)
    n, alpha = 400, 0.05
    hits = 0
    for _ in range(n):
        s = np.zeros(800)
        e = rng.normal(0, 0.02, len(s))
        for t in range(1, len(s)):
            s[t] = 0.9 * s[t - 1] + e[t]
        if first_alarm(evalue_log_path(s, phi=0.9, sigma=0.02, start=250), alpha) is not None:
            hits += 1
    assert hits / n <= alpha + 0.03   # Monte Carlo slack
