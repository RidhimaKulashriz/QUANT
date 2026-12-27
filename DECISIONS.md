# Decisions

This file lists every choice I made while building JodiCheck, and why.
Each entry is short. If a rule changes, add a new entry and bump
`RULE_VERSION` in `src/jodicheck/_metadata.py`. Old sealed records keep their old version.

## Data

**D1. Prices come from yfinance, behind an interface.**
`DataSource` in `data/interface.py` is a small protocol. Any source that returns a
daily price series can replace yfinance. Failed downloads are logged in DuckDB and in
`results/fetch_log.json`. Nothing is invented.

**D2. The calendar is "days when any stock traded", not "weekdays".**
A weekday calendar would count NSE holidays as missing data and exclude almost every stock.
The first version of the check did exactly that, so I changed it before any results were made.

**D3. Exclusion rules.**
- A stock with more than 2% missing trading days is excluded. Result: IDFCFIRSTB was excluded (7.1% missing).
- Forward fill is limited to 2 days (`max_forward_fill_days`). Longer gaps stay as NaN.
- A stock with a flagged corporate-action move (a split-like ratio with a large daily move) is dropped from the study
  until someone checks it by hand. Result: VEDL was dropped (a -65% move on 2026-04-30, ratio 0.351, probably a demerger).
- Daily moves above 30% are flagged and listed in `results/fetch_log.json`.

**D4. Survivorship bias is stated, not fixed.**
The stock list is today's list, so delisted and merged names are missing. This makes past
results look better than they were. I did not build a point-in-time universe.

**D5. The stock list is illustrative.**
`config.yaml` says so. Four names failed to download (LTIM, TATAMOTORS, BAJAJAUTO, NALCO).
I did not guess replacement tickers. Failures are reported.

**D6. No sector index series.**
The spec asks for sector indices. The config only has the Nifty 50 (`^NSEI`). Sector indices are not
downloaded yet, so they are listed as unfinished.

**D7. Symbols.**
The Nifty 50 uses Yahoo's `^NSEI`. Mahindra uses `M&M.NS`. I corrected both in the config.

## Selection (inside each training window only)

**D8. Log prices for selection and health; price levels for trading.**
Selection and health checks use log prices, as the spec asks. The trading methods use
price levels for their spread, as they were written. This mismatch is a known inconsistency.

**D9. Each pair must pass every check.**
Log prices must be non-stationary (ADF p > 0.05) and their daily change stationary (KPSS p > 0.05).
The pair must pass Engle-Granger (p < 0.05) and Johansen (trace above its 5% value).
The hedge ratio must be positive, and the half-life must be between 2 and 40 days.

**D10. Benjamini-Hochberg at 10%, across all same-sector pairs in one window.**
The test statistic is the Engle-Granger p-value. Pairs are only compared inside a sector.

**D11. At most 5 pairs, at most 2 pairs per stock.**
Pairs are taken in order of their Engle-Granger p-value.

## Trading rule

**D12. Signal at close t, trade at close t+1.**
The engine has two independent implementations that follow this rule. The earlier draft booked a
position on the same bar as its signal. I found and fixed that before any results were made.
A test (`test_lookahead.py`) checks that future prices cannot change past returns.

**D13. Z-score window = 2 x training half-life, clamped to 20 to 90 days.**
The z-score uses only past and current values (`rolling_z`), tested directly.

**D14. Entry at |z| >= 2, exit at z = 0, stop at |z| >= 4, wait until |z| < 2 after a stop.**
These are the spec values. The time stop is 3 half-lives. The window ends with a forced close,
and the close pays its cost.

**D15. Dollar weights keep each pair on one unit of gross capital.**
A pair is long 1 unit of y and short h units of x. Their dollar sizes are y and h*x.
Weights are `wy = y/(y+|h|x)` and `wx = |h|x/(y+|h|x)`. Without this step a hedge of about 20
levers the book about 20 times. That bug showed up as 125% volatility, and I fixed it.

**D16. Portfolio.**
Each pair holds 1/5 of the book. An unused slot earns zero. The book return is the sum of the pair returns divided by 5.

**D17. Kalman filter.**
Q and R are estimated by EM on training data only. The test window continues from the training end state.
I fixed two bugs: R came out 4-dimensional, and Q came out non-positive-definite. Q is now projected to be positive semi-definite.

**D18. Ornstein-Uhlenbeck band (Bertram).**
The band is chosen by a simulation of the fitted OU process, scanning L from 0.5 to 4 and
charging the round-trip cost. The simulation uses 20,000 steps and a fixed seed. An earlier version used
200,000 steps and took about 9 seconds per window. Results are cached.

**D19. Copulas by AIC.**
Gaussian, Student-t, Clayton and Gumbel are fitted on pseudo-observations, and the lowest AIC wins.

**D20. PCA residuals.**
Avellaneda-Lee style: the top principal components of the sector basket are removed, and the residual pair is traded.

**D21. GARCH and HMM are built but not wired into the study.**
`stats/garch.py` exists but has no test. `stats/hmm.py` has one lookahead test (filtered probabilities only, never smoothed ones).
Their on/off comparison (the "switch it off and compare" step) is not run yet. This is listed as unfinished.

**D22. Johansen baskets of 3 to 4 stocks are not traded.**
The Johansen test is used as a pair check only. Basket trading is listed as unfinished.

## Costs

**D23. Editable costs in `config.yaml`, mirrored in `costs.py`.**
Brokerage 0.03%, exchange 0.002%, stamp 0.015% (buy side), GST 18% on brokerage and exchange,
slippage 0.05% per side, STT 0.05% on sell legs.

**D24. Share prices stand in for futures.**
Basis and rollover are ignored. The lot size field is `futures_lot_size: 0`, meaning "not set".
I did not guess lot sizes.

**D25. Cost sweep, not a single break-even number.**
Results are run at 0x, 1x, 2x and 3x the default costs. The sweep shows where the sign of the return changes.

**D26. Capacity is not estimated.**
Square-root impact is coded (`impact_coef`) but set to 0. Without lot sizes and volume data, a capacity number would be a guess.

## Luck checks

**D27. Every trial is logged.**
`results/trials.jsonl` gets one line per trial. The trials are the six default methods and the nine Engle-Granger
entry/stop combinations. That makes 15 trials for the Deflated Sharpe and PBO.

**D28. The settings grid is shown but never used to choose.**
The grid is for display. The default settings are the ones from the spec.

**D29. Holdout: the last 252 days, run once.**
The windows are anchored at the end, so the holdout is exactly the last 252 rows.
The first run writes `results/void/holdout_run1_VOID.json`. Later runs read that file and do not re-run.
The first run wrote beta, holding days and turnover as NaN. Those fields were added to the code after the holdout run, and I did not re-run the holdout to fill them. Stated plainly in the app.

**D30. Bootstrap.** Stationary block bootstrap, average block 21 days, 1,000 paths.

**D31. Random timing.** 5,000 shifts per method (from the config). Each shift moves each test window's positions by a random
number of days and wraps inside the window. The statistic is the before-cost P&L.

**D32. Deflated Sharpe.** Bailey and Lopez de Prado (2014). The trial variance uses the daily Sharpe values of all logged trials.
An early version passed annual values and gave 0.0 for everything. I fixed the units and re-ran.

**D33. SPA test.** A simplified Hansen SPA, with Hansen's recentring rule and 1,000 stationary-block bootstrap draws.
Full Hansen SPA with studentised bootstrap is not implemented. Listed as a simplification.

**D34. PBO (CSCV).** Bailey et al. (2015), 10 blocks, all 252 half-splits.

**D35. Random same-sector pairs test is not run.** The spec asks for it. It is listed as unfinished.

## Health label

**D36. Four points, one each.** Cointegration p < 0.05; half-life 2 to 40 days; hedge ratio within 25% of its value two years earlier (504 days back); latest gap within 3 standard deviations.
Healthy = 4, Weakening = 2 or 3, Broken = 0 or 1.

**D37. Testing the label.** Each pair is labelled every 63 days on development data. "Stayed cointegrated" means the
Engle-Granger p-value on the next 126 days is below 0.05. The test uses only development data.
Results are reported whatever they are.

**D38. Break detection.** A two-sided CUSUM is in `health.py`, with the mean and sd estimated from the first year only.
The warning measures (precision, recall, lead time) come from the label test: a warning is any non-Healthy label,
and a break means the pair stopped passing the cointegration test within 126 days.

## Sealed record

**D39. Weekday 19:00 IST job.** `record.yml` runs at 13:30 UTC, Monday to Friday. GitHub cron times are in UTC.

**D40. What is published.** Only the record hash, the encrypted-copy hash, the previous hash and the rule version.
The full record (data checksum, pairs, z, state, random salt) is in the encrypted copy.

**D41. Encryption.** Fernet (AES-128-CBC with HMAC) from the `cryptography` package. The key is in GitHub Secrets as `JODICHECK_RECORD_KEY`.
Without a key the job writes nothing, so it never publishes an unencrypted record.

**D42. Reveal after 31 days.** `reveal.yml` decrypts records older than 31 days into `record_chain/revealed/`.
Existing reveals are never overwritten.

**D43. Never overwrite.** Appending an existing date raises an error. A rule change means a new `RULE_VERSION` and a new chain directory.

**D44. Deleting the newest record is not detectable from the folder alone.** The chain only checks links to earlier records.
The git history is the outside record. Anyone can compare the latest hash with an older commit.

**D45. Genesis hash.** The first record's `prev_hash` is 64 zeros. It marks the start of the chain, not data.

## App and safety

**D46. One function blocks new prices.** `safety.clip_to_allowed` and `assert_no_future_prices` drop anything newer than 30 days.
Every price read in the app goes through `data_access.load_visible_panel`. A test checks this.

**D47. No trade words.** Words such as buy, sell, long and short are checked by a test over every string in `app/text.py`.
The app says a gap is above or below normal, and makes no predictions.

**D48. Disclaimer.** "Education only. Not investment advice." is shown at the top and bottom of every page, from `main()`.

**D49. No user data.** The app stores nothing. It has no login and no forms that save input.

**D50. All copy in one file.** `app/text.py`, so Hindi can be added later.

**D51. Plain design.** One accent colour (#1f6feb), system font, no gradients, no emojis, labelled axes with units, centred layout that works on a phone.

## Tooling

**D52. Python 3.12 target.** The code was run on Python 3.13 in the build environment. The Dockerfile and CI use 3.12.

**D53. Pins are what ran.** `requirements.txt` lists the versions in the build environment. DuckDB is 2.0.1 there, so the
pyproject range was widened from `<1.0` to `<3.0`.

**D54. Tests.** pytest and Hypothesis. Each property the spec asks for has a test file. The list is in the README.

**D55. Repository.** The code is written so it can be pushed by the user with the user's own git credentials.
No access token was used or stored in this workspace.

**D56. The locked holdout is void.** The holdout in `results/void/holdout_run1_VOID.json` was run once, before three bugs were fixed:
the Benjamini-Hochberg step-up rule (so pair selection did not match the spec), copula ranks computed inside the test window, and PCA loadings fitted on the test window.
No holdout number from that lock is reported as a finding. `results/holdout_void_note.json` records this. `study.py` and the app mark the holdout as void.
User ruling (2026-12-27): use it only as a regression sanity check. A valid out-of-sample test needs new data after the code is frozen (`results/freeze_manifest.json`). Its protocol is a draft (`results/oos_protocol_DRAFT.md`) until the user approves the thresholds.

**D57. The health label does not separate Healthy from Broken.** On development data, pairs labelled Healthy stayed cointegrated at a rate of 0.086 (n=58), Broken at 0.094 (n=487). Difference −0.008, p=0.84. The "warning" flag does predict breaks (precision 0.91), which is a separate claim. The label is reported as not validated.

**D58. Universe changes and VEDL exclusion (2026-12-27).** Four tickers failed on Yahoo. Three were renamed and are fixed: LTIM→LTM, BAJAJAUTO→BAJAJ-AUTO, NALCO→NATIONALUM. TATAMOTORS is removed pending a choice between TMPV and TMCV after the 2025 demerger.
VEDL is excluded permanently through `manual_exclude` in `config.yaml`, with the demerger reason (user decision). LTM is excluded by the existing missing-day rule, because it has no history before July 2016.
The universe change was made after the first study results had been seen. The rerun changed the numbers: distance Sharpe 0.635 → 0.729, and copula and PCA moved from negative to slightly positive. This sensitivity is reported in the README.

**D59. The sealed record chain is not started.** The user chose to wait until the code is frozen. `record_chain/` stays empty. The key must be a GitHub secret and must never be stored in the workspace.

**D60. Freeze and out-of-sample protocol.** `results/freeze_manifest.json` hashes the code, config, dependencies and data snapshot. `results/oos_protocol_DRAFT.md` is a draft with proposed thresholds. The thresholds are not locked until the user approves them. Purged or CPCV walk-forward, PBO and DSR on development data come before any new test.

**D61. Audit fixes (2026-12-27), each with a test that failed before the fix** (`tests/test_audit_fixes.py`).
- PCA basket included the ^NSEI index. Now `run_pair_window` drops the index before any basket fit. PCA Sharpe moved from 0.122 to 0.297.
- A position force-closed at the end of a test window was costed but never recorded as a trade. `_force_close` now appends a trade with reason `forced_window_end`. Trade counts rose (distance 121 → 166).
- The record's gap z used a full-training-window z. The engine uses a rolling z with window `_z_window_for(half-life)`. The record now uses the same rolling z.
- Chain truncation was not detected. `public/head.json` now records the count and last hash, and `verify_head` and `verify.py` check it. Limit: someone who can rewrite both files can rewrite both. A copy outside the repo is needed to close that.
- Student-t copula used a Gaussian bivariate density on t-quantiles. Now the bivariate t density over the marginals.
- Gumbel density used the wrong exponent. Now the standard Nelsen form. Verified by integration to 1 and by a finite-difference mixed derivative of the CDF.
- Fresh clone crashed with a raw DuckDB error: the price database is git-ignored. `PriceStore.load_panel` now raises `NoPriceData` with the fetch command.
- SPA bootstrap resampled the raw differences, so the null centred on the observed mean and clearly better methods looked average (p = 0.47 for a method with t = 17). Now demeaned before resampling. Pure noise across three methods gives p = 0.44.

**D62. Health warning claim withdrawn.** The README said the warning flag "predicts breaks" with precision 0.91. The base rate of breaks is also 0.909, so the lift is 1.00 (p = 0.85). The flag has no skill. `health_test.warning_lift` now reports lift against the base rate, and the README uses it.

**D63. Open: copula fitted on price levels.** `CopulaMethod.fit` takes pseudo-observations of raw price levels. Levels trend, so their ranks are not stationary, and the Kendall tau that drives the copula choice can be spurious. The Gumbel and Student-t maths are fixed (D61). The levels design is NOT changed. Switching to returns or spreads is a design change, and the user has to decide it.

**D64. Checked, not found wrong, not yet tested.** Kalman state is saved between fit and generate (`_last_x`, `_last_P`), so the "unsaved state" concern does not apply. The Kalman smoother covariance, OU z-scale and cost units, hedge-weight units, and the order of multiple testing relative to filtering are NOT yet checked. See STATUS.md.


## Round 3 (audit fixes, rerun)

- R3-1. SPA recentring follows the spec: mu_c = mu where the statistic is at or above the threshold, else 0; resampling is raw (no demeaning). Consequence: a clearly bad method alone gets p ≈ 0.47 instead of 1.0. This is a resampling artifact, reported as such, not as evidence the method is good.
- R3-2. Gumbel copula h-function corrected to C * A^(1/θ−1) * a^(θ−1) / u. Covered by a numerical-derivative test.
- R3-3. Kalman: em_train keeps the final filtered state; smoother cross-covariance uses Ps[t+1] @ C.T. Covered by a brute-force posterior test.
- R3-4. Selection: Benjamini-Hochberg runs over all candidate pairs first; hard filters are applied afterwards (accept_pairs).
- R3-5. OU: z is measured in stationary-sd units (sigma_stat = sigma_eps / sqrt(1 − φ²)); costs are converted into z units (ou_cost_in_z).
- R3-6. Backtest hedge sign: the x-leg move carries sign(hedge). Latent while require_positive_hedge is on.
- R3-7. Emptied chain with public/head.json present fails in verify.py and the app (chain_status). Records without a head also fail.
- R3-8. The study now saves dev_returns.csv and timing_null.csv; charts are drawn only from saved files (scripts/make_charts.py).
- R3-9. Results after the round-3 rerun replace the pre-fix numbers (distance dev Sharpe 0.845, was 0.729; see results/study.json). Pre-fix numbers are not cited.
- R3-10. VEDL stays excluded permanently (reason in config.yaml). Price history is not adjusted.
- R3-11. The old holdout is void. results/void/holdout_run1_VOID.json is not cited and was not re-run.
- R3-12. Holdout file moved to `results/void/holdout_run1_VOID.json`. The study guard reads that path, so the holdout still cannot re-run. The file stays in git history.
- R3-13. Synthetic universe: optional random break days per broken pair (`random_breaks`). Default off, so earlier results are unchanged.
- R3-14. Bond Fragility Score: break label is the planted break day (synthetic only). A data-based label (EG p >= 0.10 at t+H) was tried first and rejected: it fired on 71–82% of true and fake rows, because of low test power. It is kept as a check only.
- R3-15. BFS evaluation: purged split (rows with t + H >= split are dropped), two pre-declared spread settings (0.97 default, 0.90 faster), pair-level bootstrap for Brier differences. Result: the score does not clearly beat the base rate or the p-value model.
- R3-16. Test for the reveal workflow added (`tests/test_reveal.py`). Records older than 31 days are published; newer ones stay sealed.
- R3-17. TATAMOTORS: user chose TMPV.NS (2026-12-27). TMPV has a 40% price break on 2025-10-14 (ratio 0.5985), flagged by the corporate-action check. Excluded by the same rule as VEDL; price history not adjusted. Results unchanged (the study already dropped TMPV). Exception to the rule is an open user decision. TMCV not used.
- R3-18. Hedge sizing corrected in Distance, PCA and Copula (branch fix/hedge-sizing). Distance and Copula hedge = last training close y/x; PCA hedge = beta_returns * y/x. The old Distance hedge (ratio of averages of normalised prices, about 1 for any pair) left pairs with different price levels unhedged in dollars. Effect: distance Sharpe 0.85 -> 0.46; random-timing p 0.0006 -> 0.032. Old numbers kept in results/before_hedge_fix/.
- R3-19. Copula now fitted and ranked on log returns (user-chosen). Old code ranked price levels against the training sample; out-of-range test prices saturated and the signal went flat. Result: copula Sharpe 0.04 -> -0.31, random-timing p 0.48 -> 0.84. Reported as a negative result. Old study in results/before_copula_returns_study.json.
- R3-20. Trial count for the Deflated Sharpe: keep 15 (the logged count). The Engle-Granger setting entry 2, stop 4 is logged twice (default run and grid). Removing the duplicate gives 14 trials and DSR 0.366 instead of 0.374 for distance. The conclusion does not change (below 0.95 either way). 15 is kept because it is the logged count and the more conservative choice. Recorded here, not silently changed. The study code was not altered.
