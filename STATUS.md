# STATUS

Last updated: 2026-12-27 (round-3 audit fixes and rerun).

## Summary

- **JodiCheck (pairs research):** audit fixes applied and tested. Study and health test rerun on the 51-stock universe. Results, charts and README updated. Not yet proven out of sample.
- **TETHER brief:** **not started.** The brief is very large. Only the bug-fix stage of its build order is complete (see below). Nothing in the TETHER list is built, tested or verified.
- **Git:** the last push (commit `1e55d6f`) predates this round. The round-3 changes are in the local project only. They are not pushed. Pushing needs a credential the user provides for this purpose; the earlier token was not stored and is not reused.

## TETHER: stage 2 (synthetic universe), done and tested

- `src/jodicheck/tether/universe.py`: planted true, fake and broken pairs with ground truth (SYNTHETIC).
- `src/jodicheck/tether/detect.py`: plain Engle-Granger detector on trailing windows, and a scorer for misses, false alarms and break detection.
- `tests/test_tether_universe.py`: six tests (determinism, label counts, AR(1) parameter recovery, unit root after break, fake independence, scorer known answer).
- `scripts/tether_universe_report.py` writes `results/tether_universe.json` and `docs/charts/06_universe_detection.png`.
- Result (SYNTHETIC): default persistence 0.97 flags 12% of true pairs and 6% of fake pairs; faster 0.90 flags 57% of true and 66% of broken pairs before the break. Detection delay is not informative and is caveated in the results file.

## Tests

- `PYTHONPATH=src pytest`: **100 passed, 2 skipped** (the skips need the price database).
- One unexplained failure in one full run (test name not captured). Not reproduced in five later full runs. Treat as an open intermittent failure.
- `ruff check src tests verify.py app.py scripts`: clean.
- Not run: fresh-clone run, GitHub workflows, Docker build, project record chain verification.

## Round-3 fixes (applied and tested)

| Area | Fix | Test |
|---|---|---|
| SPA test (`luck.py`) | Recentring follows the spec; raw resampling, no demeaning | `test_round3.py` (SPA) |
| Gumbel copula (`copula.py`) | h-function corrected | numerical derivative test |
| Kalman (`kalman.py`) | EM keeps final state; smoother cross-covariance fixed | brute-force posterior test; state carry-over test |
| Selection (`selection.py`) | BH over all candidates, then hard filters | BH test |
| OU (`halflife.py`, `ornstein_uhlenbeck.py`) | z uses stationary sd; cost converted to z units | sigma_stat and cost-in-z tests |
| Backtest hedge sign (`engine.py`) | x-leg move carries sign(hedge) (latent while `require_positive_hedge` is on) | hedge-sign move test |
| Chain head (`record/sealed.py`, `verify.py`, `app/main.py`) | `chain_status`; emptied chain with head fails | verify, status and page tests; manual check: emptied temp chain exits 1 |

Manual check, emptied temp chain: `verify.py` prints `HEAD FAIL chain has 0 records, head anchor says 3` and exits 1.

## Results (post-fix, REAL data, development period only)

Source: `results/study.json`, `results/health_test.json`. Charts in `docs/charts/`.

- Universe: 51 stocks plus the NIFTY index column; VEDL excluded permanently (see DECISIONS.md, R3-10).
- Distance method: Sharpe 0.85, DSR 0.68 (below the 0.95 bar), 61 trades, random-timing p = 0.001.
- Other methods (dev Sharpe): Engle-Granger −0.26, Kalman −0.57, OU 0.08, copula 0.29, PCA 0.10. None beats random timing (p 0.27–0.94).
- Costs: only the distance method stays positive at the default cost (total return 45%). All methods fall as costs rise.
- PBO 0.15 (252 combinations, 15 trials). SPA vs distance: p = 0.98 (no method beats distance under the spec rule).
- Health labels: Healthy 9.8% survive 126 days, Weakening 9.2%, Broken 8.8%. Healthy minus Broken: +1.0 points, p = 0.79. Warning flag lift = 1.000 (p = 0.85, no skill).

## Holdout

The first holdout run is **void**. Its file (`results/holdout_locked.json`) is not cited and was not re-run. The OOS protocol is drafted (`results/oos_protocol_DRAFT.md`) and **not locked**. No out-of-sample claim exists yet.

## Not done

- **TATAMOTORS:** still waiting on a clear choice between TMPV and TMCV (the last answer was not a choice). TMCV has data only from 2025-11-12.
- **Protocol thresholds:** not approved.
- **Project record chain (`record_chain/`):** not started. It waits until the code is frozen.
- **Intermittent tamper-test failure:** seen once in a full run, not reproduced in later runs. Not claimed fixed.
- **Licence:** MIT confirmed by the user; LICENSE file added.
- **Version:** `pyproject.toml` set to 0.1.0 to match `_metadata.py`. Rule version 1.0.0 is separate.
- **fetch.py docstring** fixed (log is `results/fetch_log.json`).
- **Reveal of an aged record**, **workflows**, **Dockerfile build**: not run.
- **Pushed README:** the local README is new; the GitHub copy is old.

## TETHER brief: what is and is not built

Build order from the brief: bug fixes, data, Tether scene, research, other scenes, engine.

| Stage | State |
|---|---|
| 1. Bug fixes | Done for the JodiCheck audit items above. The TETHER brief's own bug list is not separately tracked yet. |
| 2. Data | JodiCheck data pipeline (51 stocks) done. Synthetic universe with known answers **done and tested** (stage 2 above). |
| 3. Tether scene | **Not started** (no scene, no Bond Fragility Score, no calibration). Pair-state visuals, Bond Fragility Score, calibration and baselines are **not built**. |
| 4. Research | Not started (survival, e-values, conformal, HJB, signatures, Hawkes, etc.). |
| 5. Other scenes | Not started. |
| 6. Engine (C++ order book, Verilog, WASM) | Not started. |

Also not built from the TETHER list: the 60-second tour, poster export, sound, the research paper, DEFENCE.md, the live static site, and the performance measurements.

## Next steps

1. User chooses TMPV or TMCV.
2. User approves protocol thresholds; then the OOS protocol is locked and frozen.
3. User confirms the licence.
4. Decide whether to start TETHER now and in which order, given its size.
5. Push the round-3 state to GitHub when a credential is provided.
