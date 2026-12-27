# STATUS — honest, as of 2026-12-27

This file lists what is done, what is not, and what is still open. It is updated when the facts change. Nothing here is a result unless it names the file that holds it.

## Scope of the brief, and where each part stands

| Brief item | Status |
|---|---|
| Research fixes with failing tests (12 items) | **Partly done.** 8 fixed with tests, 1 open by decision, 3 checked but not tested. See below |
| Johansen baskets, sparse mean reversion, covariance cleaning, OU optimal stopping, HMM, GARCH, change-point detection, purged CPCV, DSR, PBO, Romano-Wolf, risk limits, market impact, Almgren-Chriss | **Partly built.** Johansen, HMM, GARCH, DSR, PBO and SPA exist from earlier work. The rest is **not started** |
| TETHER visual observatory (Three.js, D3, WebGL, nine scenes, symbol atlas, shareable moments) | **Not started** |
| Universe with known answers (planted relationships, detection delay) | **Not started** |
| Survival analysis, e-values, adaptive conformal, HJB free boundary, path signatures, Hawkes MLE | **Not started** |
| C++20 order book, SPSC queue, fuzz tests, sanitisers, latency measurement, Hawkes flow, Avellaneda-Stoikov, Verilog top-of-book | **Not started** |
| Parameter-recovery tests, property-based and differential tests, mutation testing, rerun hash | **Partly.** Reproducibility and property-style tests exist. Mutation testing and parameter recovery for every estimator are **not started** |
| Research paper PDF, DEFENCE.md (100 questions) | **Not started** |
| Live static site | **Not started** |
| Final audit | **Partly.** This file and the notes below are the audit so far |

## Research fixes (brief list, checked one by one)

Fixed, with a test that failed before the fix (`tests/test_audit_fixes.py`, 13 tests):

1. **PCA included the index.** Fixed in `run_pair_window`.
2. **Forced window-end trades not counted.** Their cost was charged, but they were missing from the trade list and `n_trades`. Fixed in `_force_close`.
3. **Record z differed from the engine's z.** The record used a full-window z. Fixed in `record/build.py`.
4. **Undetected chain truncation.** Fixed with `public/head.json` and a head check in `verify.py`. Limit: an attacker who can rewrite both files is not caught. This needs an external copy.
5. **Student-t copula density was wrong.** It used a Gaussian bivariate density on t-quantiles. Fixed.
6. **Gumbel copula density was wrong.** Fixed, and checked by integration and a finite-difference mixed derivative.
7. **SPA bootstrap centred wrongly.** Clearly better methods looked average (p = 0.47 for t = 17). Fixed by demeaning before resampling.
8. **False health-warning claim.** Precision equals the base rate (0.909 vs 0.909), so the lift is 1.00. Withdrawn from the README. `health_test.warning_lift` now reports this.

Open, decided not to change silently:

9. **Copula fitted on price levels** (D63). The density fix is in. The design is not changed. The user needs to decide.

Checked, not found wrong:

10. **Kalman state unsaved.** The state is saved between fit and generate.

Not yet checked (no test written):

11. **Kalman smoother covariance**, **OU z-scale and cost units**, **hedge-weight units**, and **multiple testing applied after filtering**. These are open. They are not claimed as correct.
12. **Fresh-clone crash.** Reproduced: a fresh clone run of the study crashed with a raw DuckDB "table prices does not exist" error, because the price database is git-ignored. Fixed: `PriceStore.load_panel` now raises `NoPriceData` with the fetch command (tested). The full suite passes in a fresh clone, with two tests skipped because they need the price database.

## Results that changed in this audit

Development study, final 50-stock universe (`results/study.json`, rerun 2026-12-27 after the fixes):

- Distance Sharpe 0.729, 166 trades (was 121, because forced exits are now counted).
- PCA Sharpe 0.297 (was 0.122, after the index was removed).
- Copula Sharpe 0.007 (was 0.054, after the density fix).
- SPA p = 0.996 (distance vs five challengers).
- PBO 0.17.

Health label (`results/health_test.json`):

- Healthy stay 0.098 (n = 61). Broken stay 0.088 (n = 533). Difference p = 0.79.
- Warning lift 1.00, p = 0.85. **No skill.**

Holdout: still void (`results/holdout_locked.json`). It is not rerun. It is a regression check only.

## Unexplained

- `tests/test_record.py::test_standalone_verify_script_fails_on_tamper` failed once in a full run right after the `verify.py` edit. It passed in six isolated runs and three full runs afterwards. The cause is not known. Do not treat the suite as proven stable until this is explained.

## What would make this honest and complete

- Settle the copula design question (D63).
- Check items 11 and 12 with tests.
- Explain the one intermittent failure.
- A valid out-of-sample test needs new data after the code is frozen (`results/freeze_manifest.json`, regenerated after these fixes). The protocol is a draft in `results/oos_protocol_DRAFT.md`. No out-of-sample claim is made.
