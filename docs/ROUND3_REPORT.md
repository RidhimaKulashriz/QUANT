# Round 3 report: audit fixes, proving tests, and what is unchecked

Branch `fix/hedge-sizing`. Verified at commit `5b43a45`: `pytest` collects 147 tests and exits 0; `ruff check .` passes.

Labels: **REAL** = built from market data (development period only); **SYNTHETIC** = planted-truth simulation; **SIMULATED** = modelled scenario.

## 1. Fixes and the test that proves each

| # | Fix | Proving test | Decision |
|---|-----|--------------|----------|
| 1 | SPA recentring follows the spec | `tests/test_round3.py::test_spa_good_and_bad_method_together`, `test_spa_noise_is_not_rejected`, `tests/test_audit_fixes.py::test_spa_rejects_nothing_for_clearly_bad_methods_and_accepts_good_ones` | R3-1 |
| 2 | Gumbel copula h-function | `tests/test_round3.py::test_gumbel_h_function_is_the_u_derivative_of_the_cdf`; `tests/test_audit_fixes.py::test_gumbel_density_integrates_to_one_and_matches_cdf` | R3-2 |
| 3 | Kalman EM and smoother cross-covariance | `tests/test_round3.py::test_kalman_smoother_matches_brute_force_posterior`, `test_kalman_state_carries_from_training_into_test_window` | R3-3 |
| 4 | Benjamini-Hochberg before hard filters | `tests/test_round3.py::test_bh_counts_every_pair_tested_not_only_the_survivors`; `tests/test_selection_bh.py` | R3-4 |
| 5 | OU z in stationary-sd units; costs in z units | `tests/test_round3.py::test_ou_sigma_stat_is_the_stationary_sd`, `test_ou_cost_is_converted_into_z_units` | R3-5 |
| 6 | Backtest hedge sign | `tests/test_round3.py::test_move_is_spread_change_over_gross_notional_for_either_hedge_sign` | R3-6 (latent while `require_positive_hedge` is on) |
| 7 | Emptied chain with a head fails verification | `tests/test_round3.py::test_verify_script_fails_on_emptied_chain_with_head`, `test_chain_status_reports_head_problem_for_emptied_chain`, `test_app_verify_page_shows_head_failure_for_emptied_chain` | R3-7 |
| 8 | Reveal publishes only records older than 31 days | `tests/test_reveal.py::test_reveal_publishes_only_old_records`, `test_reveal_refuses_without_key` | R3-16 |
| 9 | Hedge sizing (equal dollars at entry) in Distance, PCA, Copula | `tests/test_hedge_sizing.py` (6 tests; failing before the fix, passing after) | R3-18 |
| 10 | Copula fitted and ranked on log returns (user choice) | `tests/test_copula_returns.py::test_copula_signal_does_not_saturate_outside_training_range`, `test_copula_signal_built_from_returns_is_scale_free` | R3-19 |
| 11 | PCA basket never contains the index | `tests/test_audit_fixes.py::test_pca_basket_never_contains_the_index` | — |
| 12 | Open position at window end counted as a trade | `tests/test_audit_fixes.py::test_open_position_at_window_end_is_a_counted_trade` | — |
| 13 | Warning reported as skill only when it beats no-skill | `tests/test_audit_fixes.py::test_warning_with_no_skill_is_not_reported_as_skill`, `test_warning_that_predicts_breaks_is_reported_as_skill` | — |
| 14 | Chain truncation detected | `tests/test_audit_fixes.py::test_chain_truncation_is_detected`; `tests/test_record.py` | — |
| 15 | Old holdout VOID; study guard blocks re-run | `results/void/holdout_run1_VOID.json`; R3-11, R3-12 | Not a test fix; holdout not cited |
| 16 | Trial count for deflated Sharpe decided (15 kept) | Recorded in DECISIONS.md R3-20 | Not silently changed |

Pre-fix numbers are kept for comparison in `results/before_hedge_fix/` and `results/before_copula_returns_study.json`. Effect of the hedge fix on the distance strategy: dev Sharpe 0.85 → 0.46; random-timing p 0.0006 → 0.032. Effect of the copula change: Sharpe 0.04 → −0.31; random-timing p 0.48 → 0.84.

## 2. Results after the fixes (REAL, development period only)

- Distance: Sharpe 0.459, 61 trades, total return 12.5%.
- Engle-Granger: Sharpe −0.257. Kalman: −0.570. OU Bertram: 0.083. Copula: −0.308. PCA: −0.109.
- Bootstrap 95% CI for distance annualised Sharpe: −0.15 to 1.05 (includes zero).
- Deflated Sharpe (15 trials): distance 0.374; no strategy reaches 0.95.
- Health label: not validated. Healthy minus Broken stay rate +0.010 (p 0.79). Reported as a negative result.

## 3. Unchecked, open, or wrong until fixed

- **Data check:** all 8 daily moves of 25% or more across the 50 stocks were matched to news (commit `5b43a45`). Not checked: smaller moves, and whether adjusted closes match quoted prices. UNIONBANK's cached trough (19.17) differs from a quoted level of about 22.65 in May 2020; the drawdown size is roughly consistent.
- **Tests:** the earlier pytest flake was not reproduced in about 55 full runs. It is not claimed fixed.
- **TATAMOTORS:** DECISIONS.md R3-17 and config.yaml record the user's choice of TMPV. The exception question (whether to allow TMPV despite the 40% price break) is still open. TMCV is not used.
- **Engine:** the C++20 order book passes its correctness tests and a mutation test. Its hot path still allocates and no latency has been measured. WASM and Verilog are not built.
- **Tether (full), Spectrum (three views), Order Book City, 3D scenes, paper PDF, CI run, Docker build:** not built. See STATUS.md.
- **Holdout:** void. No out-of-sample claim is made.
- **Push:** `fix/hedge-sizing` is on GitHub at `5b43a45`. The `round-3-audit-fixes` remote branch (`2a8d37e`) has not been updated.
