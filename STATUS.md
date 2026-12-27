# STATUS

Last updated: 2026-12-27. Branch `round-3-audit-fixes`.

## Summary

- **JodiCheck (pairs research):** audit fixes applied and tested. Study and health test rerun on real data (51 stocks). Charts and README updated. Not validated out of sample; the prospective OOS protocol is drafted but not locked.
- **TETHER brief:** only the first stages are built, all on synthetic data. Most of the brief is **not built** (list below).
- **Git:** the round-3 work is pushed to the branch `round-3-audit-fixes`. `main` is untouched. It holds the user's commit `4388372`, which removes two README headings.

## Tests

- `PYTHONPATH=src pytest`: **108 passed** (with the price cache present; 2 tests skip without it).
- `ruff check src tests verify.py app.py scripts`: clean.
- **Intermittent failure:** one full run failed early in round 3 (test name not captured). Eleven later full runs passed. It is still open and not explained.
- Not run: fresh-clone test with data download; Docker build (Docker not installed here); the reveal workflow in GitHub.

## Round-3 fixes (applied and tested)

| Area | Fix | Test |
|---|---|---|
| SPA test (`luck.py`) | Recentring per spec, raw resampling | `test_round3.py` |
| Gumbel copula | h-function corrected | numerical-derivative test |
| Kalman | EM keeps final state; smoother cross-covariance | brute-force posterior test |
| Selection | Benjamini-Hochberg over all candidates first | BH test |
| OU | z in stationary-sd units; cost converted to z | sigma_stat and cost-in-z tests |
| Backtest hedge sign | x-leg move carries sign(hedge) (latent while `require_positive_hedge` is on) | hedge-sign test |
| Chain head | emptied chain with head fails in `verify.py` and the app | verify, status and page tests; manual check exits 1 |
| Reveal | records older than 31 days published; newer stay sealed; no key refuses | `tests/test_reveal.py` (2 tests) |
| Holdout file | moved to `results/void/holdout_run1_VOID.json`; study guard points there, so it still does not re-run | none (manual check) |

## Results (real data, development period only)

Source: `results/study.json`, `results/health_test.json`. Charts 01–05 in `docs/charts/`.

- Universe: 51 stocks plus the NIFTY index column. VEDL excluded permanently (DECISIONS R3-10).
- Distance method (after hedge fix): Sharpe 0.46, DSR 0.38 (below the 0.95 bar), 61 trades, random-timing p = 0.032. Before the fix: Sharpe 0.85, DSR 0.68, p = 0.0006. It is still the only method below 0.05 on random timing.
- Other methods (dev Sharpe): Engle-Granger −0.26, Kalman −0.57, OU 0.08, copula 0.29, PCA 0.10. None beats random timing.
- Costs: only the distance method stays positive at the default cost (total return 12.5% after the fix; 45% before).
- PBO 0.35 after the fix (0.15 before), 252 combinations, 15 trials. SPA vs distance p = 0.974 after the fix (0.980 before). Simplified Hansen SPA, not the full studentised version (D33).
- Health labels: no skill. Healthy minus Broken +1.0 point, p = 0.79. Warning lift 1.000, p = 0.85.

## Holdout

The first holdout run is **void**. Its file is `results/void/holdout_run1_VOID.json`. It is not cited and was not re-run. The OOS protocol is drafted (`results/oos_protocol_DRAFT.md`) and **not locked**. No out-of-sample claim exists.

## TETHER: what is built (all SYNTHETIC)

| Piece | Where | Result |
|---|---|---|
| Synthetic universe with planted true, fake and broken pairs | `src/jodicheck/tether/universe.py` | 6 tests (determinism, labels, AR(1) recovery, unit root after break, fake independence, scorer) |
| Plain cointegration detector and scorer | `src/jodicheck/tether/detect.py`; `results/tether_universe.json`; chart 06 | Default persistence 0.97: flags 12% of true pairs, 6% of fake pairs. Faster 0.90: 57% of true, 66% of broken before the break. Detection delay is not reported as a finding. |
| Bond Fragility Score: definitions, features, label | `src/jodicheck/tether/bfs.py` | 4 tests (no lookahead, label equals planted break, Brier and log loss known values, ECE known value) |
| Calibration against baselines, purged split, pair bootstrap | `src/jodicheck/tether/evaluate.py`; `scripts/tether_bfs_report.py`; `results/tether_bfs.json`; chart 07 | **Does not clearly beat baselines.** Faster setting: Brier 0.0617 (BFS) vs 0.0620 (base rate) vs 0.0618 (p-value); bootstrap interval for the base-rate difference is about −0.0006 to +0.0001. Default setting: BFS worse than base rate, with only 6 test breaks. |

A label that asked whether the pair still passed the test was dropped. It fired on pairs that never broke (71–82% of rows), because the test has low power. It is kept as a check only.

## TETHER: first scene built (static page)

- `site/index.html`: the **Tether** scene as a static page. Two synthetic pairs (one holds, one breaks, with the break marked), the plain test's results, and the Bond Fragility Score verdict with its interval. Palette and fonts follow the brief. Labelled SYNTHETIC. No external resources.
- Tests: `tests/test_site.py` checks that the page builds, loads nothing external, carries the palette and labels, and states the verdict.
- **Not checked:** a visual screenshot (no browser is set up here), so overlaps and mobile layout are unverified.

## Branch fix/hedge-sizing: task log

- **A3 Copula on returns (user-chosen, "returns not prices"): DONE, RESULT NEGATIVE.**
  - Bug: copula ranked price LEVELS against the training sample. Out-of-range test prices pinned to 0 or 1, so the signal went flat. Test `tests/test_copula_returns.py::test_copula_signal_does_not_saturate_outside_training_range` failed on the old code (std of signal = 0) and passes now.
  - Fix: copula fit and ranked on log returns; mispricing index = cumulated gap (zero at end of training).
  - Scale test: `test_copula_signal_built_from_returns_is_scale_free` passes.
  - Full suite: 121 passed; lint clean.
  - Study rerun (REAL data), copula only: Sharpe 0.04 -> -0.31; total return 0.7% -> -7.6%; trades 49 -> 60; random-timing p 0.48 -> 0.84; DSR 0.06 -> 0.005. Other methods unchanged; SPA p 0.974 -> 0.968; PBO 0.349 -> 0.313.
  - Old study kept at results/before_copula_returns_study.json. The returns-based copula is not better. It is reported as is, and not tuned.
  - PCA already used returns, so no change was needed there.
- **TETHER Constellation scene (SYNTHETIC): DONE.** site/constellation.html; 45 planted pairs; flag share linked 0.125, severed 0.063, fake 0.060. Tests: tests/test_constellation.py (4 tests). Layout checked at 1280 and 390 px. Other eight scenes: NOT DONE.
- **TETHER Luck Machine scene (REAL, development period only): DONE.** site/luck_machine.html; random-timing nulls (5,000 per method) vs real results; p recomputed from saved samples and matches study.json exactly. Tests: tests/test_luck_machine.py (4). Layout checked at 1280 and 390 px. Not corrected for the 15 settings tried; the deflated Sharpe is.
- **TETHER Strategy Graveyard scene (REAL, development period only): DONE.** site/strategy_graveyard.html; all 15 logged trials. Takeaway computed from the log: 10 of 15 buried; Engle-Granger grid spans -0.50 to +0.28. Tests: tests/test_strategy_graveyard.py (5). Layout checked at 1280 and 390 px.
  - DECIDED (R3-20): keep 15 trials. Removing the duplicate gives DSR 0.366 vs 0.374; conclusion unchanged. Closed.
  - (Original note:) Engle-Granger at entry 2, stop 4 is logged twice (default run and grid). Distinct settings = 14. The deflated Sharpe still uses 15. Decision needed: fix the count (and rerun DSR) or keep 15 and disclose. Not changed here.
- **TETHER Autopsy scene (SYNTHETIC): DONE.** site/autopsy.html; pair chosen by rule (broken pair with most pre-break flags): broken_24, flagged on 5 of 18 days before the break and 1 of 20 after. Tests: tests/test_autopsy.py (4). Layout checked at 1280 and 390 px. Scenes done: Constellation, Luck Machine, Strategy Graveyard, Autopsy (4 of 9). Not done: Tether (full), Parameter Terrain, Spectrum, Order Book City, Symbol Atlas.
- **TETHER Parameter Terrain scene (REAL, development period only): DONE.** site/parameter_terrain.html; Engle-Granger entry x stop grid (3 x 3) from the logged trials; range -0.50 to +0.28, 3 of 9 positive. Tests: tests/test_parameter_terrain.py (3). Layout checked at 1280 and 390 px. The grid is a sensitivity check, not a search.
  - Scene status: 5 of 9 signature scenes done (Constellation, Luck Machine, Parameter Terrain, Autopsy, Strategy Graveyard). Not done: Tether (full), Spectrum, Order Book City, Symbol Atlas.
- **DATA QUALITY (systematic check of moves of 25% or more: DONE; smaller moves and level accuracy: NOT checked).** Source: `results/data_check_large_moves.csv`, all 50 stocks, from the study panel.
  - 8 moves of 25% or more. All 8 match news reports, and none is a bad print found so far:
    - 2017-10-25: BANKBARODA +31%, CANBK +39%, PNB +46%, SBIN +28%, UNIONBANK +34% (PSU bank rally after the recapitalisation announcement). Close-to-close figures differ from the intraday figures in the news (e.g. PNB +36% intraday).
    - 2020-03-23: AXISBANK -28% (COVID crash; news reports -27% to -30% intraday).
    - 2020-03-26: INDUSINDBK +45% (news: close 436.95 from 301.2).
    - 2025-03-11: INDUSINDBK -27% (news: close 656.8, -27.06%, after the derivatives accounting disclosure).
  - NOT CHECKED: moves below 25%; whether adjusted closes match quoted prices (UNIONBANK level differs: 19.17 cached vs about 22.65 quoted in May 2020; the drawdown magnitude is roughly consistent).
  - Study impact: no bad print found among the large moves. The check is not a full audit.
- **TETHER Symbol Atlas scene (REAL, development period only): BUILT, TESTED (5 tests), DATA CHECK OPEN.** site/symbol_atlas.html; 50 stocks (study universe, TMPV and VEDL excluded, index excluded), last 252 days removed. Survivorship caveat stated. Layout checked at 1280 px (after fixing an inverted drawdown axis). The takeaway includes the UNIONBANK -90% max drawdown; it is roughly consistent with quoted prices (see the data-quality item).
  - Scene status: 6 of 9 signature scenes built. Not done: Tether (full), Spectrum (not defined in the brief), Order Book City (needs the C++ engine).
- **C++ order book, correctness baseline: DONE (not the target design).** engine/include/book.hpp, engine/src/book.cpp, engine/tests/test_book.cpp, engine/run_tests.sh.
  - Price-time priority, partial fills, cancels, input rejection. Differential test vs a brute-force reference (20 runs x 2,000 random ops, every fill and invariant checked).
  - Build: g++ -std=c++20 with -Werror and AddressSanitizer + UndefinedBehaviorSanitizer. Result: all tests passed, exit 0.
  - Mutation check: a last-in-first-out bug is caught by the price-time test (exit 1).
  - NOT DONE in the engine: the hot path still allocates (std::map, std::deque); no cache-aligned ladder, no intrusive queues, no SPSC queue, no binary feed handler, no pre-trade risk or kill switch, no deterministic replay, latency measured for the baseline only (see below; not for an optimised design), no hardware counters, no fuzzing beyond the differential test, no WASM build.
  - Verilog top-of-book: DONE. GitHub Actions run 52115045479 (job `verilog`, commit 622e581) passed: Icarus Verilog installed in CI, 11 checks in the self-checking testbench, job fails on any mismatch. Planted-bug mutants were caught locally.
- **Spectrum: DEFINED by the user as ALL THREE views (not built).** (1) Spread of luck: how results vary across random seeds and settings. (2) Spectral view: frequency content of each pair's spread (cycles and half-lives). (3) Sector spectrum: how pair results vary by sector. Each needs its own data and tests.
- **Spectrum scene: BUILT (REAL, development period only), with two gaps against the definition.** site/spectrum.html; results/spectrum.json; scripts/build_spectrum.py; tests/test_spectrum.py (6 tests, all numbers recomputed from saved files). Hub link added; hub test count updated 6 to 7.
  - View 1 (spread of luck): Sharpe of the 15 logged trials across methods and settings. GAP: no random-seed variation is in the saved results, so seeds are not shown.
  - View 2 (spectrum of spreads): histogram of reversion half-lives of the 23 accepted pair-windows. Not a frequency transform.
  - View 2b (spectral view, frequency content): BUILT, scripts/build_spectral_view.py, results/spectral_view.json. Periodogram of an OLS log-spread over the 126-day test span, detrended, three period bands, control = 5 random partners per window (seed 20261227). RESULT (negative): accepted pairs do not show more slow-band power than control. Slow band 68.1% vs 69.8%; difference -1.7 points, 95% bootstrap interval -8.0 to +4.0 (includes zero). Lowest band is least resolved over 126 days. Pair-windows are not independent.
  - View 3 (sector spectrum): accepted pair-windows per sector with median half-life. Selection is within-sector only, and the test confirms every accepted pair has both legs in one sector.
  - Needs your confirmation: whether these three views match what you meant. Gaps 1 and 2 are open.
- **A1 Hedge sizing (Distance, PCA, Copula): DONE** (tests, fix, study rerun, README and charts corrected).
  - Proof: `tests/test_hedge_sizing.py` (6 tests, failing before the fix); study rerun in `results/study.json`; old numbers in `results/before_hedge_fix/study.json`; README correction note and table; charts 01 to 05 regenerated.
  - Result: Distance Sharpe 0.85 -> 0.46, DSR 0.68 -> 0.38, random-timing p 0.0006 -> 0.032, PBO 0.15 -> 0.35. PCA Sharpe 0.10 -> -0.11. Copula 0.29 -> 0.04. Signals unchanged, so trade counts unchanged.
  - SPA re-derived by the study rerun: p = 0.974 after the fix (was 0.980). Simplified SPA, see D33.
  - Previously (historical): PARTLY.
  - Bug: Distance used a ratio of averages of normalised prices (about 1 for any pair), so pairs with very different prices were not hedged in dollars. Copula hard-coded hedge = 1. PCA used a return beta as a price-unit hedge.
  - Test: `tests/test_hedge_sizing.py` uses stocks at Rs 10 and Rs 5000. Before the fix, 6 tests failed (Distance x2, Distance control, Copula x2, PCA).
  - Fix: hedge = last training close ratio y/x (Distance, Copula); hedge = beta_returns * y/x (PCA, beta exposed in fit_info).
  - Proof: 6 hedge tests pass; full suite 119 passed; ruff clean.
  - NOT DONE yet: study rerun with old vs new numbers side by side; README and chart corrections for this change.
- Remaining work from the brief: NOT DONE. The labels "A2 to D16" used in earlier replies were shorthand, not a written plan; no task list exists in the repo. Open items: copula and PCA on returns and sectors (exact requirement unclear, needs user confirmation); the universe and trade-count explanations; fresh-clone rerun; risk limits; research methods; C++ engine and WASM; Verilog top-of-book; remaining TETHER scenes and charts; screenshots; paper; DEFENCE.md; static site; CI on GitHub; Dockerfile.
- Push: not pushed. The branch is local only. Pushing to main is not permitted by the rules of this request, and the token provided in chat was not used.

## TETHER: e-value alarm (SYNTHETIC; guarantee does not hold as implemented)

- `src/jodicheck/tether/evalue.py`: AR(1) fit on past data; two-sided e-process on standardised one-step residuals; alarm at e >= 1/alpha.
- `tests/test_evalue.py`: known log e-value for zero residuals; large shock triggers alarm; AR(1) parameter recovery; false-alarm rate controlled with the TRUE parameters.
- `scripts/tether_evalue_report.py` -> `results/tether_evalue.json`, chart 08. Results (1000 simulated paths, alpha 0.05):
  - null false-alarm rate with true parameters: 4.4% (holds alpha)
  - null false-alarm rate with parameters estimated from 250 days: 18.2%; from 500 days: 9.9%. **The anytime guarantee does not hold on real data as implemented.**
  - break at day 600: detected in 86%, median delay 137 days, but 14% of break paths alarm before the break.

## TETHER: not built

Still not built, and not claimed: the other eight scenes; 3D views; the shareable moments (Snap the Tether, Beat Random, poster export, 60-second tour); the supporting charts with tooltips, zoom and maths drawers; survival analysis; e-values; adaptive conformal intervals; HJB; path signatures; Hawkes; the C++ engine; the Verilog top-of-book; the WASM engine; the deeper engine; the research paper; DEFENCE.md; the live site beyond the single page.

## Earlier list (kept for reference)

- **Tether scene** (the interactive pair-state view), the Constellation, Luck Machine, Parameter Terrain, Spectrum, Order Book City, Autopsy, Strategy Graveyard and Symbol Atlas scenes.
- **Shareable moments:** Snap the Tether, Beat Random, poster PNG export, 60-second autoplay tour.
- **Supporting charts** with tooltips, zoom, maths drawers and source links.
- **Survival analysis** for break hazard; **e-value** alarms with false-alarm check; **adaptive conformal** intervals; **HJB** free-boundary entry and exit; **experimental path signatures and persistent homology**; **Hawkes** MLE with time-rescaling checks.
- **Extensions:** Johansen baskets, sparse mean reversion, covariance cleaning, OU optimal stopping, HMM, GARCH, change-point detection (the current CUSUM is a proxy), purged CPCV, DSR and PBO for the new work, Romano-Wolf, risk limits, market impact, Almgren-Chriss.
- **Engine:** C++20 order book (price-time, no hot-path allocation, SPSC queue, fuzz tests, sanitizers, measured latency), Hawkes flow, Avellaneda-Stoikov, Verilog top-of-book with testbench (no Verilog simulator is installed here), WASM engine in the Order Book City scene. g++ is available; nothing has been written for it yet.
- **Deeper engine:** cache-aligned price ladder, intrusive queues, binary feed handler, pre-trade risk checks and kill switch, deterministic replay, latency without coordinated omission, hardware counters.
- **Verification:** parameter recovery for every estimator (only the simulator and the OU spread are checked), property-based and differential tests, mutation testing, reproducibility hash.
- **Visuals:** God Mode split screen, Hazard Weather map, Evidence Meter, Decision Surface, Topology Barcode, Flight Recorder, optional sound (off by default).
- **Hostile audit** of TETHER as a whole, and the research paper PDF.
- **DEFENCE.md** with 100 interview questions and answers.
- **Static live site**, one-command reproduction, CI for the TETHER parts.

## Other open items

- **TATAMOTORS:** you chose TMPV. The study excludes it under the same rule as VEDL (40% price break on 2025-10-14, price history not adjusted). Results are unchanged. Whether to allow an exception is still open. TMCV is not used.
- **README:** you chose to keep your version. The "What surprised me" and "What failed" sections are removed from the branch README.
- **Project record chain (`record_chain/`):** not started. It waits until the code is frozen.
- **Workflows:** the three YAML files parse, and the CI commands pass locally. They have not run on GitHub.
- **Dockerfile:** not built (no Docker here).
- **Fresh-clone run with the data download:** not done.
- **`results/holdout_locked.json`:** moved to `results/void/` with the name `holdout_run1_VOID.json`. It is still in the git history and is still readable.
- **Holdout:** you approved the protocol thresholds. The protocol is not yet locked, because the code is still changing. Lock it once the code is frozen.

## Engine latency (SYNTHETIC workload, measured on the baseline book)

- Build: g++ 14.2.0, -std=c++20 -O2 -DNDEBUG, Intel Xeon 2.60 GHz, x86_64. Script: engine/bench/run_bench.sh. Output: results/engine_latency.json. Test: tests/test_engine_latency.py (2 tests).
- Workload: 1,000,000 ops, fixed seed. 10% cancel, 70% resting limit orders, 20% aggressive orders that may cross. First 10% of ops are not timed.
- Five runs. Median throughput 2.07 million ops/s (range 1.97M to 2.25M). Median latency across runs: p50 167 ns, p90 432 ns, p99 6.9 µs, p99.9 14.0 µs.
- Not measured: timer overhead (steady_clock per op). Not corrected for coordinated omission. Hot path still allocates, so these are baseline numbers, not the target design.
- The benchmark uses random orders, not a market replay. No claim about live latency.

## Order Book City and WASM (SYNTHETIC)

- BUILT: engine/wasm/wasm_api.cpp compiled with zig's clang (pip package ziglang 0.17.1): wasm32-wasi, reactor model, -Oz, exports limited to the book API. Module: engine/wasm/order_book.wasm, 38,778 bytes. Imports only fd_close, fd_seek, fd_write (stubbed in the page).
- Added Book::qty_at (sum of resting lots at one price); native test added; engine/run_tests.sh passes.
- Tests: tests/test_order_book_wasm.py (hand-worked sequence, expected values derived by hand; reset) under wasmtime; tests/test_order_book_city.py (embedded module equals the built file; SYNTHETIC label).
- Page: site/order_book_city.html. Runs the WASM in the browser, orders generated from a seeded PRNG (70% rest, 20% cross, 10% cancel). Checked in headless Chromium: 200 orders, 69 fills, no JavaScript errors.
- Not done: WASM is not timed in the browser; the latency numbers on the page come from the native benchmark (different build). Hot path still allocates. Order Book City is a synthetic demo, not a market feed.

## Final-round items (this session)

- **Hot path (FastBook): BUILT and measured.** engine/include/fast_book.hpp, engine/src/fast_book.cpp. Fixed 256-tick window (orders outside are rejected: a stated difference from the baseline), preallocated pool, open-addressing index, intrusive FIFO per level. Differential test vs the baseline: 20 x 2000 random steps plus rejection and overflow tests, ASan/UBSan clean; planted mutation (fills at taker price) caught. Benchmark on the same 1M-op workload: same fills (361,765) and resting end (475,477) as the baseline; five-run medians 5.79M ops/s, p50 114 ns, p99 408 ns; allocations in the timed loop: 0 in every run (counted with a replaced operator new). Results: results/engine_latency_fast.json. Test: tests/test_engine_latency.py.
- **Verilog top-of-book: DONE in CI.** Actions run 52115045479 passed on 622e581 (Icarus Verilog 12.0 locally; apt version in CI). See hw/run_tests.sh and .github/workflows/verilog.yml.
- **CI: UPDATED, not run on GitHub.** .github/workflows/ci.yml now has three jobs: python (ruff, pytest), engine (engine/run_tests.sh with sanitizers), wasm (WASM tests). Record and reveal workflows now commit as QUANT AGENT. A clean clone of the branch (committed files only, no data_cache) passes the full pytest suite with exit 0; two tests skip for lack of local data. The GitHub run itself has not been observed.
- **Dockerfile: DONE in CI.** GitHub Actions run 52116225656 (job `docker`, commit abe206f) passed: the image built, the container started, /_stcore/health returned "ok" and / returned 200. Docker is not installed in the sandbox, so this was checked only in CI.
- **Paper: BUILT.** docs/paper/JodiCheck_paper.pdf (4 pages, 3 figures), built by scripts/build_paper.py from saved results. Negative results and limits are stated. Rendered and checked page by page.
- **3D scenes: NOT built.** No 3D renderer is in the workspace; the README and site pages are 2D. Not started.
- **Tether full stages: NOT built, and not defined.** The brief lists "Tether (full)" without stage definitions in the workspace. This needs the stage list from you before any work.

