# DEFENCE: 100 questions and answers

Every number here comes from the repo: `results/study.json`, `results/trials.jsonl`, `results/health_test.json`, `results/tether_*.json`, `DECISIONS.md`, `STATUS.md`. Where something is not built or not verified, the answer says so. Labels: REAL (development period only, Yahoo adjusted closes), SYNTHETIC (generated data with known answers).

## A. The question and the claim

1. **What does the project claim?** Only that a few simple pairs strategies are tested honestly on Indian large-cap stocks, and that the honest result is weak. It does not claim a profitable strategy.
2. **What is the best result?** Distance-based pairs trading: development Sharpe 0.46 after the hedge fix (was 0.85 before it). Deflated Sharpe 0.37, below the usual 0.95 bar.
3. **Is the best result real?** Not confirmed. It beats random timing at p = 0.03, but it fails the deflated-Sharpe bar and the PBO is 0.31.
4. **Is there an out-of-sample result?** No. The holdout is void (see Q80). No out-of-sample claim exists until the prospective test completes.
5. **Who is it for?** A reviewer or interviewer who wants to see how strategy claims get checked, and what happens when they fail.
6. **What is the single most important lesson?** One wrong hedge formula moved the headline Sharpe by almost half. Checks catch what intuition misses.
7. **Why publish a negative result?** Because a repo that only shows wins teaches the wrong thing. The honest result is the deliverable.
8. **What is "development" data?** All dates before the last 252 trading days. The study tunes and compares only on this part.
9. **What is the holdout?** The last 252 trading days, set aside. It has been used once and is now void (Q80).
10. **What does "REAL" mean in the app?** Actual historical prices from Yahoo Finance, development period only.

## B. Data

11. **Where do prices come from?** Yahoo Finance via yfinance, cached in DuckDB (`data_cache/prices.duckdb`, git-ignored). Adjusted closes.
12. **Why adjusted closes?** They account for dividends and splits, so returns are comparable across time. The cost is that price levels differ from quoted prices.
13. **How big is the universe?** 50 stocks plus the Nifty index (`^NSEI`, used as a market reference only), from 2015-01-01 to 2026-12-24.
14. **Which tickers are excluded and why?** VEDL, permanently: its price history is not adjusted for a corporate action, recorded in `config.yaml` and DECISIONS. TMPV is also excluded: a 40% price break on 2025-10-14 that is not adjusted.
15. **Why not guess substitutes for the failed tickers?** The user-supplied symbols were used exactly. Guessing a replacement would silently change the universe.
16. **What is survivorship bias here?** The universe is today's constituents. Stocks that failed or left the index are missing, which flatters the results. It is stated in the README and on the Symbol Atlas page.
17. **Are there bad prices?** Some large one-day moves were checked against news. The 2017-10-25 public-sector bank rally and the 2020-03-26 IndusInd rebound are real events. The UNIONBANK drawdown is roughly consistent with quoted prices, not exact. A systematic check of all 50 stocks has not been done. This is open.
18. **Why does the UNIONBANK level differ from quoted prices?** The cache holds adjusted closes. The May 2020 low is 19.17 in the cache, against about 22.65 quoted.
19. **How are missing days handled?** Dropped per stock on the common trading calendar. A short history is not padded.
20. **What is the data-quality status?** Partly checked. Not closed. Clear in STATUS.md.

## C. Pair selection

21. **How are pairs chosen?** Each log price must be non-stationary (ADF test, KPSS test), then the pair must cointegrate (Engle-Granger), using the training window only.
22. **Why log prices?** Returns and spreads are then in percentage terms, comparable across stocks at different price levels.
23. **How are multiple tests handled?** Benjamini-Hochberg over all candidate pairs before the filters (round-3 fix).
24. **Why use a training window?** Pairs and hedges are estimated on past data and then traded on later data, so no test-period information reaches the decision.
25. **What is the cointegration p-value's weakness?** Power is low on short windows. At window 250 and phi 0.97, power is about 8% at n = 40 (Errors & Dead Ends in STATUS).
26. **How many pairs are traded?** Up to `max_pairs` per training window, with equal capital and a cap on how often one stock appears.

## D. Strategies

27. **What is the distance method?** Normalised price paths; trade when the spread between them is large, and expect it to close.
28. **What is Engle-Granger here?** Cointegration residual with a hedge from an OLS regression on the training window.
29. **What is the Kalman hedge?** A time-varying hedge ratio, estimated by a Kalman filter. Development Sharpe -0.57: it lost money.
30. **What is OU/Bertram?** An Ornstein-Uhlenbeck model fitted to the spread, with entry and exit bands. Development Sharpe 0.08.
31. **What is the copula method?** A copula links the two stocks' return ranks. It was changed to log returns: the old price-level version saturated outside the training range. Sharpe 0.04 before, -0.31 after the change. The change made it worse. Reported, not tuned.
32. **What is PCA?** Strips the common market factors from returns, then trades the residual spread. Sharpe -0.11 after the hedge fix.
33. **Why do the hedges matter?** A hedge sets how many shares of each stock to hold. A wrong hedge means the two legs do not match in rupees, so the spread's profit or loss is misstated.
34. **What was the hedge bug?** Distance used a ratio of averages of normalised prices, which is about 1 for any pair. Pairs with very different price levels were not hedged in rupees. Copula hard-coded the hedge to 1.0.
35. **How was the hedge bug found?** A test with stocks at ₹10 and ₹5000. Six tests failed before the fix and pass after it.
36. **What did the hedge fix change?** Distance Sharpe 0.85 to 0.46. Random-timing p 0.0006 to 0.032. PBO 0.15 to 0.35 (later 0.31 after the copula change). Trade counts unchanged, since signals did not change.
37. **What is the shared trading rule?** Rolling z-score of the spread with a window of two half-lives (clamped 20 to 90). Enter at |z| ≥ 2, exit at z = 0, stop at |z| ≥ 4, time stop at 3 half-lives. Signal at close t, trade at t + 1.
38. **Why trade the next day?** A signal computed at today's close cannot be traded at today's close. Trading at t + 1 avoids lookahead.
39. **What are the costs?** STT 0.05% on futures sells; stamp duty on buy legs; slippage 0.05% per side; GST 18% on brokerage and exchange fees.
40. **Are costs realistic?** They are a model, not measured fills. The cost sweep (0x to 3x) shows how sensitive the result is.
41. **What happens at 2x costs?** Distance total return falls from 12.5% at the default cost to 8.9% at 2x and 5.2% at 3x (post-fix, `results/study.json`). Gross Sharpe before costs is 0.57.

## E. Statistics: luck and overfitting

42. **What is the random-timing test?** Keep each method's trades but move their dates at random, 5,000 times. The p-value is the share of random runs at or above the real result, with a +1 correction.
43. **What did it find?** Distance p = 0.032. Engle-Granger 0.61, Kalman 0.94, OU 0.27, copula 0.84, PCA 0.71.
44. **What is the deflated Sharpe ratio?** The probability that the true Sharpe is above zero, after correcting for how many trials were tried and for skew and kurtosis.
45. **What is the DSR for distance?** 0.37 (15 trials). Below the 0.95 bar, so not confirmed.
46. **Why 15 trials?** The logged count. The Engle-Granger setting at entry 2, stop 4 is logged twice. Removing it gives 14 trials and DSR 0.366. The conclusion does not change. Decision R3-20: keep 15, the conservative choice.
47. **What is PBO?** The probability of backtest overfitting: how often the best in-sample setting ranks below median out-of-sample, across combinations of splits. It is 0.31 now.
48. **What is SPA?** A test of whether the best method beats the baseline, after allowing for searching across methods. Here it is a simplified version (D33), p = 0.97. Not the full studentised Hansen test.
49. **What does a p-value of 0.97 mean?** Strong evidence that no method beats distance on this data. It is not evidence that distance works.
50. **Why bootstrap the Sharpe?** To get a confidence interval. After the hedge fix, distance's bootstrap 95% interval for the annualised Sharpe is -0.15 to 1.05 (point estimate 0.46). It includes zero.
51. **Why does the trial log matter?** Every setting tried is counted. A search that is not counted makes results look better than they are.
52. **What is a parameter grid, and why show it?** A 3 by 3 grid of entry and stop thresholds. It shows how the result moves: Engle-Granger ranges from -0.50 to +0.28. One good setting means little.
53. **What is the "graveyard"?** Every logged trial, sorted by Sharpe. 10 of 15 had no positive development Sharpe.

## F. Health labels (negative result)

54. **What were the health labels?** "Healthy", "Weakening" and "Broken", meant to say whether a pair is still cointegrated.
55. **Did they predict anything?** No. Healthy pairs kept working 9.8% of the time, Broken pairs 8.8%. Difference +1.0 point, p = 0.79.
56. **Did the warning flag add information?** No. It fired on 90.9% of pairs, the same share that broke anyway. Lift 1.000.
57. **What was withdrawn?** An earlier claim that the warning "predicts breaks". Withdrawn (D62). The base rate was the same.
58. **Why is this in the README?** It is the cleanest negative result in the project, and it changes what a reader should believe.

## G. TETHER: the Bond Fragility Score (synthetic)

59. **What is the Bond Fragility Score?** A calibrated probability that a pair breaks within its trading horizon. It uses change-point probability, Kalman hedge drift, half-life growth and volatility regime.
60. **How is "break" defined?** Before fitting: a planted break day inside the horizon, for pairs that were cointegrated at time t. The data-based label (Engle-Granger p ≥ 0.10 at t + H) was rejected: it fired on 71 to 82% of true and fake rows, because test power is low.
61. **What is the horizon?** 126 trading days.
62. **Does it beat the baselines?** No, not clearly. Faster setting (phi 0.90): BFS Brier 0.0617, p-value 0.0618, base rate 0.0620. BFS minus base rate: -0.00025, 95% CI -0.00061 to +0.00007. The interval includes zero.
63. **What does the default setting show?** Too few test breaks: 6 in 287 rows. Not usable.
64. **What is the split?** Purged at t = 1200, with the horizon dropped at the boundary so no label straddles it.
65. **How is uncertainty estimated?** A 500-replicate pair bootstrap.
66. **Is this a finding?** No. It is synthetic. It is groundwork: the method runs on data where the answer is known.
67. **Why generate synthetic data at all?** So that every detection can be scored against a known truth. A method that cannot find a planted break cannot be trusted on real data.
68. **What did the universe test find?** Persistence 0.97: flag rate 0.125 on true pairs, 0.060 on fake, 0.063 on broken before the break. The plain test barely separates linked from severed pairs.
69. **What is detection delay?** Not informative here: the detector flags most broken pairs weakly before the break, so the first unflagged day sits close to the break by construction.

## H. Statistical methods in the brief not yet built

70. **Survival analysis for break hazard?** Not built.
71. **E-value anytime-valid alarms?** An e-value output exists (results/tether_evalue.json) but the simulated false-alarm check is not reviewed here. Treat as not verified.
72. **Adaptive conformal intervals?** Not built.
73. **HJB free-boundary entry and exit?** Not built.
74. **Path signatures and persistent homology?** Not built.
75. **Hawkes MLE with time-rescaling?** Not built.
76. **Johansen baskets, HMM, GARCH, change-point detection?** Not built, except change-point probability as a BFS feature.
77. **Purged CPCV?** Not built. The split is a purged single split.
78. **Romano-Wolf and benchmark-adjusted tests?** Not built. The SPA test is the nearest.
79. **Risk limits, market impact, Almgren-Chriss?** Not built.

## I. Holdout and protocol

80. **Why is the holdout void?** It was run once and its numbers were looked at, so it cannot serve as a clean test. It stays on disk as `results/void/holdout_run1_VOID.json` for regression checks only.
81. **Can the void numbers be quoted?** No. They are never a finding.
82. **What is the prospective protocol?** A draft exists (`results/oos_protocol_DRAFT.md`). It is not locked: the code is still changing. It will be locked once the code is frozen.
83. **What does "freeze the candidate" mean?** Code SHA, data snapshot hash, config, dependencies and seeds recorded. Partly done in `results/freeze_manifest.json`.
84. **What is the next 252 days?** The intended final out-of-sample window, if power is adequate. Power is not yet checked.
85. **Why shadow trade first?** To see the system's real behaviour on live prices before any money is involved.

## J. Engineering and reproducibility

86. **What is the test count?** 146 passing, lint clean, at the latest commit.
87. **What is the intermittent failure?** A pytest failure seen once earlier, not reproduced. Investigated: 7 full runs clean after the investigation, and many before it. One clock-dependent test (`test_30day_block`) was pinned to a fixed date. Not claimed as the cause.
88. **How is reproducibility checked?** Seeds are fixed in the tests and study. The study rerun is deterministic for the same data.
89. **Does the repo run from a clean clone?** Not verified in a fresh clone. This is open.
90. **Is there CI?** A workflow file exists. It has not been run on GitHub.
91. **Is there a Dockerfile?** One exists in the older project copy. Not built here: Docker is not installed in this sandbox.
92. **What is git-ignored?** The price cache (`data_cache/`, `*.duckdb`). The scenes that read it store their outputs as committed JSON, so the pages work without the cache.
93. **How are commits attributed?** All commits are authored QUANT AGENT.
94. **Is anything pushed?** No. The branch `fix/hedge-sizing` is local. A push needs a credential set up outside the chat.

## K. Scenes and the website

95. **What scenes are built?** Six: Constellation, Luck Machine, Parameter Terrain, Strategy Graveyard, Autopsy, Symbol Atlas. Each has a label, a takeaway, a maths drawer and a source link.
96. **What is not built?** Tether (full), Spectrum (not yet defined), Order Book City (needs the engine). The 3D scenes and shareable moments are not built.
97. **How was layout checked?** Screenshots at 1280 and 390 px, with a check for horizontal overflow. Several overlaps were found and fixed (inverted axis, clipped legend, labels over bars).
98. **Is the site static?** Yes: HTML and inline SVG. No server, no network calls.
99. **What is the hub page?** `site/scenes.html`. It links only to pages that exist, and lists what is not built.
100. **What is the single most honest sentence about this project?** The strongest strategy in it does not survive the checks that matter, and the project says so.
