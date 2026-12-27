"""Sanity checks for the luck tools on data where the answer is known."""

import numpy as np

from jodicheck.luck import deflated_sharpe, pbo_cscv, spa_pvalue


def test_deflated_sharpe_is_lower_with_more_trials():
    r = np.random.default_rng(0).normal(0.001, 0.01, 1000)
    few = deflated_sharpe(r, n_trials=1)["dsr_probability"]
    many = deflated_sharpe(r, n_trials=500)["dsr_probability"]
    assert many <= few


def test_pbo_is_high_for_pure_noise_and_low_for_real_skill():
    rng = np.random.default_rng(1)
    noise = rng.normal(0, 0.01, size=(1200, 20))
    skill = noise.copy()
    skill[:, 0] += 0.003          # one trial has real, constant skill
    assert pbo_cscv(skill, n_splits=8)["pbo"] < pbo_cscv(noise, n_splits=8)["pbo"] + 1e-9


def test_spa_does_not_reject_pure_noise():
    rng = np.random.default_rng(2)
    diffs = rng.normal(0, 0.01, size=(800, 5))
    assert spa_pvalue(diffs, n_boot=300, seed=0)["p_value"] > 0.05
