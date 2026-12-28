<p align="center"><img src="docs/screens/banner.svg" alt="JodiCheck: do stocks that move together stay together?" width="100%"></p>

# JodiCheck

[![CI](https://github.com/RidhimaKulashriz/QUANT/actions/workflows/ci.yml/badge.svg)](https://github.com/RidhimaKulashriz/QUANT/actions/workflows/ci.yml)
![C++20](https://img.shields.io/badge/C%2B%2B-20-00599C) ![Python](https://img.shields.io/badge/Python-3.12-3776AB) ![WebAssembly](https://img.shields.io/badge/WebAssembly-654FF0) ![Licence](https://img.shields.io/badge/licence-MIT-green)

**Do stocks that move together keep moving together, and can you trade it after costs?**
A pairs-trading research study on Indian listed companies, with a C++ order book and an interactive website that audits backtests.

![Two stocks drift apart and the gap closes](docs/visual/idea_animation.svg)

<p align="center"><a href="#the-answer">Answer</a> · <a href="#see-it">Demo</a> · <a href="#how-it-fits-together">Architecture</a> · <a href="#the-maths">Maths</a> · <a href="#order-book">Order book</a> · <a href="#reproduce-the-study">Run it</a> · <a href="#limits">Limits</a></p>

## The answer

One method, the **distance** method, beat random timing (p = 0.03). Its **deflated Sharpe ratio is 0.37, below the 0.95 bar**, so I do not claim an edge.

| | Result | Data |
|---|---|---|
| Distance method, Sharpe after costs | 0.46 (bootstrap interval −0.15 to 1.05) | REAL, development period |
| Total return at default / 3× costs | 12.5% / 5.2% | REAL |
| Fast order book throughput | 5.8M operations a second (median of 5 runs) | SYNTHETIC |
| Latency p50 / p99 / p99.9 | 114 / 408 / 603 ns, timer cost included | SYNTHETIC |
| Fast book against reference book | 5,000 seeds × 2,000 steps, no mismatches | SYNTHETIC |

## See it

**C++ order book running in the browser** (simulated orders)

![Animated order book liquidity heatmap](docs/screens/orderbook.gif)

| Project summary | Backtest auditor |
|---|---|
| ![Summary of results and latency](docs/screens/summary.png) | ![Backtest auditor checks](docs/screens/auditor.png) |

<details><summary><b>Quant analytics screen</b></summary>

![Rolling Sharpe, tail risk and correlations](docs/screens/analytics.png)

The stock correlation map needs the live price feed, so it is empty in this capture.
</details>

## How it fits together

```mermaid
flowchart LR
  Y[Yahoo Finance prices] --> P[Python study<br/>6 methods + luck checks]
  P --> R[(results/)]
  R --> W[Website<br/>React]
  C[C++ order books] --> T[Differential tests<br/>and benchmarks]
  T --> R
  C --> A[WebAssembly] --> W
  Y --> D[Pair desk API] --> W
```

## How a trade works

![Gap crossing entry and exit levels](docs/visual/anim/zscore.svg)

![Fit on the past, test on the next block](docs/visual/anim/walkforward.svg)

## The maths

The gap between two stocks, fitted on past data only in each training window:

```math
z_t = \frac{\ln A_t - \alpha - \beta \ln B_t}{\sigma}
```

The deflated Sharpe ratio asks whether the result beats the best that luck would produce from $N$ tries:

```math
DSR = \Phi\left(\frac{(SR - SR_0)\sqrt{T-1}}{\sqrt{1 - \gamma_3 SR + \frac{\gamma_4 - 1}{4} SR^2}}\right)
```

$SR$ is the daily Sharpe, $T$ the number of days, $\gamma_3$ skew, $\gamma_4$ kurtosis and $SR_0$ the luck benchmark.

<details><summary><b>The terms in plain words</b></summary>

- **Pair trade:** buy one stock and sell a related one, betting the gap between them closes.
- **Sharpe ratio:** return for each unit of risk.
- **Deflated Sharpe:** a Sharpe score marked down for how many things were tried.
- **Differential test:** run a fast program and a simple one on the same input and compare every step.
- **p99 latency:** 99 out of 100 operations finish within this time.
</details>

## Results in motion

![Equity curves drawing over time](docs/visual/anim/equity.svg)

![Sharpe by method](docs/visual/anim/sharpe.svg)

![Return by year](docs/visual/anim/heatmap.svg)

![Latency percentiles](docs/visual/anim/latency.svg)

To redraw these: `python scripts/build_readme_animations.py`

## Mistakes that changed the results

- **Hedge sizing.** Fixing it cut the distance method's Sharpe from 0.85 to 0.46.
- **Copula signal.** The first version ranked prices, not returns. After the fixes its Sharpe went from 0.29 to −0.31.
- **Holdout.** It is **void**. None of its results are cited, and no out-of-sample claim is made.

![Sharpe before and after the hedge fix](docs/visual/anim/hedge.svg)

## Six methods, same rules

| Method | Sharpe | Total return | Trades |
|---|---|---|---|
| Distance | **0.46** | 12.5% | 61 |
| OU bands | 0.08 | 1.7% | 81 |
| PCA | −0.11 | −6.9% | 60 |
| Engle-Granger | −0.26 | −9.9% | 62 |
| Copula | −0.31 | −7.6% | 60 |
| Kalman hedge | −0.57 | −19.3% | 58 |

![How each result is produced](docs/visual/readme/pipeline.svg)

| Costs | Deflated Sharpe |
|---|---|
| ![Return by method as costs rise](docs/visual/readme/costs.svg) | ![Deflated Sharpe against the 0.95 bar](docs/visual/readme/scorecard.svg) |
| **Random timing** | **Health labels (negative result)** |
| ![Real strategy against random timing](docs/visual/readme/timing_null.svg) | ![Stay rate by health label](docs/visual/readme/health.svg) |

## What did not work

- "Healthy" pairs stayed linked 9.8% of the time and "Broken" pairs 8.8% (p = 0.79). The labels do not predict survival.
- The Bond Fragility Score did not clearly beat the base rate (SYNTHETIC).
- The break alarm promises at most 5% false alarms only with known parameters. With estimated ones it is about 18% (SYNTHETIC).

![Equity curves, development period](docs/charts/05_equity_dev.png)

## Order book

![A buy order matching against asks](docs/visual/anim/matching.svg)

Two C++ implementations in `engine/`:

- `book.hpp`: a simple reference book.
- `fast_book.hpp`: a 256-tick window, preallocated node pool, open-addressing index and a FIFO queue per price level. No heap allocations in the timed loop.

The fast book is checked against the reference step by step. To run the large version:

```bash
cd engine
g++ -std=c++20 -O2 -Iinclude src/book.cpp src/fast_book.cpp tests/test_fast_book.cpp -o /tmp/diff && /tmp/diff 5000
```

Latency was measured on a synthetic workload (10% cancels, 70% resting, 20% aggressive), not a market replay.

## Year by year (REAL, development period)

| Method | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|---|---|---|---|
| distance | -0.2% | 2.5% | -0.3% | 8.5% | 1.7% | -2.1% | 0.0% | 2.1% | 0.0% |
| engle granger | 0.2% | -0.3% | -8.0% | -4.3% | 3.5% | -1.9% | 0.0% | 0.8% | 0.0% |
| kalman | 0.5% | -4.8% | -4.8% | -14.2% | 4.8% | -0.5% | -0.0% | -0.9% | 0.0% |
| ou bertram | 0.2% | 2.9% | 3.9% | 1.3% | -6.6% | -0.3% | 0.1% | 0.5% | 0.0% |
| copula | -1.6% | 3.0% | -1.7% | 2.8% | -8.4% | -2.2% | 0.0% | 0.6% | 0.0% |
| pca | 0.4% | -3.2% | 3.2% | -2.9% | -5.1% | -2.2% | -0.0% | 2.9% | 0.0% |

## Cost stress: total return at 0× to 3× costs

| Method | 0× | 1× | 2× | 3× |
|---|---|---|---|---|
| distance | 15.8% | 12.5% | 8.9% | 5.2% |
| engle granger | -7.2% | -9.9% | -12.8% | -15.9% |
| kalman | -17.0% | -19.3% | -21.7% | -24.3% |
| ou bertram | 0.4% | 1.7% | -3.7% | -10.7% |
| copula | -4.9% | -7.6% | -10.5% | -13.5% |
| pca | -4.5% | -6.9% | -9.6% | -12.4% |

## Engle-Granger: Sharpe by entry and stop

| Entry / stop | 3.0 | 4.0 | 5.0 |
|---|---|---|---|
| 1.5 | -0.35 | -0.50 | -0.50 |
| 2.0 | -0.27 | -0.26 | -0.26 |
| 2.5 | 0.28 | 0.23 | 0.23 |

## A simulated market with known answers (SYNTHETIC)

We planted 15 true pairs, 15 fake pairs and 15 pairs that break at day 600, then ran the plain cointegration test. Because we wrote the answers in, we can count its misses and false alarms exactly.

![Share of planted pairs flagged](docs/visual/readme/detection_synthetic.svg)

- Default setting (spread persistence 0.97): the test flags 12.5% of true pairs and 6.0% of fake pairs. The 6% false-alarm rate is close to the 5% it is set to.
- Faster setting (persistence 0.90): it flags 57% of true pairs and 66% of breaking pairs.

## Bond Fragility Score: does it beat the simple baselines? (SYNTHETIC, negative result)

The score estimates the chance that a linked pair breaks within 126 trading days. We fitted it on the earlier part of the simulated history and scored it on the later part. The baselines are the plain base rate and the cointegration p-value alone.

![Bond Fragility Score calibration](docs/charts/07_bfs_calibration.png)

| Setting | Test breaks | Score (Brier, lower is better) | Base rate | p-value only |
|---|---|---|---|---|
| Faster spreads (persistence 0.90) | 59 of 890 | 0.0617 | 0.0620 | 0.0618 |

**The score does not clearly beat the baselines.** Its advantage over the base rate has a 95% interval from about −0.0006 to +0.0001, which includes zero. Under the default setting there are only 6 breaks in the test period, too few for a useful test.

## A break alarm that is not yet trustworthy (SYNTHETIC)

![E-value alarm](docs/charts/08_evalue_alarm.png)

We built an alarm for "this pair has broken", using an e-process: a running score designed to rarely fire while nothing changes. The design promises at most a 5% false-alarm rate, but only when the model's parameters are known. With parameters estimated from 250 days of history, the false-alarm rate rises to about 18%. On simulated data the alarm caught 86% of planted breaks, with a median delay of 137 days. We report this limitation rather than hide it.

## What surprised me

- A single bug in how the trade size was set (hedge sizing) moved the best method's Sharpe from 0.85 to 0.46. Small-looking mistakes in position sizing matter more than the choice of signal.
- The copula, which looked positive before the hedge fix, turned negative after the signal was changed to use returns. It was never a good method; the earlier result was partly an artifact.
- Two methods had positive returns at default costs (distance and OU bands), but only the distance method beat random timing, and only at p = 0.03. Headline returns alone would have overstated the result.

## All study charts

![cost sweep](docs/charts/01_cost_sweep.png)

![sharpe by method](docs/charts/02_sharpe_by_method.png)

![random timing null](docs/charts/03_random_timing_null.png)

![health negative result](docs/charts/04_health_negative_result.png)

![universe detection](docs/charts/06_universe_detection.png)

## Data tables

<details><summary><b>Accepted pairs (23 pair-windows)</b></summary>

| Pair | Window | Half-life (days) | p-value |
|---|---|---|---|
| BPCL / POWERGRID | 2017-10-19 | 8.9 | 0.0012 |
| DABUR / NESTLEIND | 2017-10-19 | 11.8 | 0.0022 |
| BPCL / NTPC | 2017-10-19 | 10.1 | 0.0028 |
| AXISBANK / ICICIBANK | 2018-10-26 | 11.0 | 0.001 |
| HINDALCO / TATASTEEL | 2018-10-26 | 9.0 | 0.0017 |
| EICHERMOT / HEROMOTOCO | 2018-10-26 | 10.1 | 0.0018 |
| CANBK / UNIONBANK | 2019-05-07 | 9.2 | 0.0005 |
| CANBK / PNB | 2019-05-07 | 9.0 | 0.0009 |
| INFY / TCS | 2019-11-11 | 15.8 | 0.0007 |
| HINDALCO / NATIONALUM | 2019-11-11 | 8.8 | 0.0011 |
| SAIL / TATASTEEL | 2019-11-11 | 14.8 | 0.0026 |
| HINDALCO / SAIL | 2019-11-11 | 13.7 | 0.0032 |
| INFY / TCS | 2020-05-18 | 12.0 | 0.0011 |
| HINDUNILVR / NESTLEIND | 2020-05-18 | 11.3 | 0.0015 |
| JSWSTEEL / NATIONALUM | 2020-05-18 | 16.3 | 0.0029 |
| LUPIN / SUNPHARMA | 2020-11-12 | 12.5 | 0.0 |
| BIOCON / SUNPHARMA | 2020-11-12 | 13.8 | 0.0009 |
| HINDUNILVR / NESTLEIND | 2020-11-12 | 10.9 | 0.0011 |
| HCLTECH / TCS | 2020-11-12 | 10.0 | 0.0022 |
| BANKBARODA / CANBK | 2020-11-12 | 13.5 | 0.0025 |
| NTPC / ONGC | 2021-05-20 | 10.6 | 0.0002 |
| INDIANB / SBIN | 2022-05-25 | 9.1 | 0.0019 |
| CANBK / UNIONBANK | 2023-12-04 | 13.7 | 0.0004 |

</details>

<details><summary><b>Stock universe (50 symbols)</b></summary>

| Symbol | Yearly volatility | Worst fall |
|---|---|---|
| AUROPHARMA | 36.4% | -66.2% |
| AXISBANK | 33.1% | -63.1% |
| BAJAJ-AUTO | 25.5% | -42.3% |
| BANKBARODA | 41.5% | -83.3% |
| BIOCON | 33.2% | -58.8% |
| BPCL | 33.6% | -50.1% |
| BRITANNIA | 24.2% | -37.7% |
| CANBK | 41.6% | -82.9% |
| CIPLA | 26.0% | -47.9% |
| COALINDIA | 28.8% | -64.6% |
| DABUR | 23.3% | -32.0% |
| DIVISLAB | 31.5% | -59.5% |
| DRREDDY | 26.4% | -55.9% |
| EICHERMOT | 30.9% | -60.7% |
| FEDERALBNK | 35.3% | -69.7% |
| GAIL | 32.7% | -61.7% |
| HCLTECH | 26.6% | -34.7% |
| HDFCBANK | 22.2% | -41.1% |
| HEROMOTOCO | 27.6% | -58.2% |
| HINDALCO | 38.5% | -68.2% |
| HINDUNILVR | 22.2% | -30.5% |
| ICICIBANK | 30.5% | -51.5% |
| INDIANB | 44.9% | -89.6% |
| INDUSINDBK | 40.5% | -85.0% |
| INFY | 26.5% | -36.5% |
| ITC | 24.6% | -55.3% |
| JSWSTEEL | 33.4% | -65.7% |
| KOTAKBANK | 26.1% | -36.5% |
| LUPIN | 29.8% | -73.4% |
| M&M | 30.0% | -72.3% |
| MARICO | 24.7% | -38.1% |
| MARUTI | 27.2% | -58.3% |
| NATIONALUM | 42.5% | -64.7% |
| NESTLEIND | 22.8% | -32.0% |
| NMDC | 36.7% | -53.4% |
| NTPC | 26.2% | -46.8% |
| ONGC | 33.3% | -71.1% |
| PNB | 41.9% | -87.6% |
| POWERGRID | 25.0% | -29.6% |
| RELIANCE | 27.1% | -45.1% |
| SAIL | 43.6% | -79.3% |
| SBIN | 32.6% | -59.5% |
| SUNPHARMA | 28.6% | -71.5% |
| TATACONSUM | 29.9% | -44.3% |
| TATASTEEL | 36.1% | -64.5% |
| TCS | 23.2% | -34.4% |
| TECHM | 29.3% | -46.6% |
| TVSMOTOR | 31.6% | -67.2% |
| UNIONBANK | 44.0% | -90.4% |
| WIPRO | 25.5% | -50.0% |

</details>

## Code guide

<details><summary><b>Every Python module</b></summary>

| Module | What it does |
|---|---|
| [`jodicheck/__init__.py`](src/jodicheck/__init__.py) | JodiCheck: is this pair of NSE stocks still a pair? |
| [`jodicheck/_metadata.py`](src/jodicheck/_metadata.py) | Project metadata. |
| [`jodicheck/app/__init__.py`](src/jodicheck/app/__init__.py) | app subpackage. |
| [`jodicheck/app/data_access.py`](src/jodicheck/app/data_access.py) | Price access for the app. Every read goes through the 30-day guard. |
| [`jodicheck/app/guards.py`](src/jodicheck/app/guards.py) | Public-safety checks for what the app shows (no Streamlit imports). |
| [`jodicheck/app/main.py`](src/jodicheck/app/main.py) | JodiCheck Streamlit app. Run with:  streamlit run src/jodicheck/app/main.py |
| [`jodicheck/app/text.py`](src/jodicheck/app/text.py) | Every word the app shows. Keep all copy here so Hindi can be added later. |
| [`jodicheck/backtest/__init__.py`](src/jodicheck/backtest/__init__.py) | backtest subpackage. |
| [`jodicheck/backtest/engine.py`](src/jodicheck/backtest/engine.py) | Two backtest engines that must agree. |
| [`jodicheck/backtest/walkforward.py`](src/jodicheck/backtest/walkforward.py) | Walk-forward backtest: train 504 days, trade the next 126, roll by 126. |
| [`jodicheck/config.py`](src/jodicheck/config.py) | Load and validate ``config.yaml``. |
| [`jodicheck/costs.py`](src/jodicheck/costs.py) | Editable cost model. |
| [`jodicheck/data/__init__.py`](src/jodicheck/data/__init__.py) | data subpackage. |
| [`jodicheck/data/checks.py`](src/jodicheck/data/checks.py) | Data-quality checks. |
| [`jodicheck/data/fetch.py`](src/jodicheck/data/fetch.py) | Download the configured universe, check it, and store it in DuckDB. |
| [`jodicheck/data/interface.py`](src/jodicheck/data/interface.py) | Replaceable data source interface. |
| [`jodicheck/data/store.py`](src/jodicheck/data/store.py) | Local price cache in DuckDB with a content checksum. |
| [`jodicheck/data/synthetic.py`](src/jodicheck/data/synthetic.py) | Labelled synthetic price data. |
| [`jodicheck/health.py`](src/jodicheck/health.py) | Health label for a pair, and a test of whether the label means anything. |
| [`jodicheck/health_test.py`](src/jodicheck/health_test.py) | Test the health label itself. |
| [`jodicheck/luck.py`](src/jodicheck/luck.py) | Proof-against-luck tests. |
| [`jodicheck/metrics.py`](src/jodicheck/metrics.py) | Performance and risk metrics. |
| [`jodicheck/record/__init__.py`](src/jodicheck/record/__init__.py) | Sealed weekday record (hash chain, encrypted copies, reveal after 31 days). |
| [`jodicheck/record/build.py`](src/jodicheck/record/build.py) | Build and seal today's record. |
| [`jodicheck/record/reveal.py`](src/jodicheck/record/reveal.py) | Publish the plain record once it is 31 days old. |
| [`jodicheck/record/sealed.py`](src/jodicheck/record/sealed.py) | Sealed daily record: hash chain + encrypted copy. |
| [`jodicheck/safety.py`](src/jodicheck/safety.py) | Public-safety controls. |
| [`jodicheck/selection.py`](src/jodicheck/selection.py) | Pair selection inside a single training window. |
| [`jodicheck/stats/__init__.py`](src/jodicheck/stats/__init__.py) | stats subpackage. |
| [`jodicheck/stats/cointegration.py`](src/jodicheck/stats/cointegration.py) | Cointegration tests: Engle-Granger and Johansen. |
| [`jodicheck/stats/correction.py`](src/jodicheck/stats/correction.py) | Benjamini-Hochberg false-discovery-rate correction. |
| [`jodicheck/stats/garch.py`](src/jodicheck/stats/garch.py) | GARCH(1,1) conditional volatility. |
| [`jodicheck/stats/halflife.py`](src/jodicheck/stats/halflife.py) | Half-life and Ornstein-Uhlenbeck (OU) estimation. |
| [`jodicheck/stats/hmm.py`](src/jodicheck/stats/hmm.py) | Two-state Gaussian HMM regime filter. |
| [`jodicheck/stats/hurst.py`](src/jodicheck/stats/hurst.py) | Hurst exponent via the rescaled-range (R/S) method. |
| [`jodicheck/stats/stationarity.py`](src/jodicheck/stats/stationarity.py) | Stationarity tests (ADF and KPSS). |
| [`jodicheck/strategies/__init__.py`](src/jodicheck/strategies/__init__.py) | strategies subpackage. |
| [`jodicheck/strategies/base.py`](src/jodicheck/strategies/base.py) | Shared strategy types. |
| [`jodicheck/strategies/copula.py`](src/jodicheck/strategies/copula.py) | Copula dependence method. |
| [`jodicheck/strategies/distance.py`](src/jodicheck/strategies/distance.py) | Distance method (Gatev, Goetzmann and Rouwenhorst, 2006). |
| [`jodicheck/strategies/engle_granger.py`](src/jodicheck/strategies/engle_granger.py) | Engle-Granger cointegration with a fixed (OLS) hedge ratio. |
| [`jodicheck/strategies/kalman.py`](src/jodicheck/strategies/kalman.py) | Causal Kalman-filter hedge ratio. |
| [`jodicheck/strategies/ornstein_uhlenbeck.py`](src/jodicheck/strategies/ornstein_uhlenbeck.py) | Ornstein-Uhlenbeck method with Bertram-style entry/exit bands. |
| [`jodicheck/strategies/pca.py`](src/jodicheck/strategies/pca.py) | PCA residual statistical arbitrage (Avellaneda and Lee, 2008/2010). |
| [`jodicheck/strategies/registry.py`](src/jodicheck/strategies/registry.py) | Name -> class map for the six pair methods, so the app and pipeline can pick a method by its short name. |
| [`jodicheck/study.py`](src/jodicheck/study.py) | Run the full study on the stored prices. |
| [`jodicheck/tether/bfs.py`](src/jodicheck/tether/bfs.py) | Bond Fragility Score (BFS): a calibrated probability that a cointegrated pair breaks within a horizon H, using only data up to the forecast date. |
| [`jodicheck/tether/detect.py`](src/jodicheck/tether/detect.py) | Score a plain cointegration detector against the synthetic truth (label: SYNTHETIC). |
| [`jodicheck/tether/evaluate.py`](src/jodicheck/tether/evaluate.py) | Fit and score the Bond Fragility Score against baselines. Probabilities, not decisions. |
| [`jodicheck/tether/evalue.py`](src/jodicheck/tether/evalue.py) | Anytime-valid break alarm from an e-process (SYNTHETIC evaluation only). |
| [`jodicheck/tether/universe.py`](src/jodicheck/tether/universe.py) | Synthetic universe with known answers (label: SYNTHETIC). |

</details>

<details><summary><b>Every test file</b></summary>

| File | Test functions |
|---|---|
| [`test_30day_block.py`](tests/test_30day_block.py) | 5 |
| [`test_app_safety.py`](tests/test_app_safety.py) | 4 |
| [`test_audit_fixes.py`](tests/test_audit_fixes.py) | 10 |
| [`test_break_even.py`](tests/test_break_even.py) | 1 |
| [`test_copula_returns.py`](tests/test_copula_returns.py) | 2 |
| [`test_costs.py`](tests/test_costs.py) | 3 |
| [`test_data_checks.py`](tests/test_data_checks.py) | 4 |
| [`test_engine_latency.py`](tests/test_engine_latency.py) | 3 |
| [`test_engines.py`](tests/test_engines.py) | 1 |
| [`test_evalue.py`](tests/test_evalue.py) | 4 |
| [`test_false_positive.py`](tests/test_false_positive.py) | 1 |
| [`test_handcalc_trade.py`](tests/test_handcalc_trade.py) | 1 |
| [`test_health.py`](tests/test_health.py) | 4 |
| [`test_hedge_sizing.py`](tests/test_hedge_sizing.py) | 4 |
| [`test_lookahead.py`](tests/test_lookahead.py) | 3 |
| [`test_luck_tools.py`](tests/test_luck_tools.py) | 3 |
| [`test_order_book_wasm.py`](tests/test_order_book_wasm.py) | 2 |
| [`test_record.py`](tests/test_record.py) | 8 |
| [`test_reproducibility.py`](tests/test_reproducibility.py) | 3 |
| [`test_reveal.py`](tests/test_reveal.py) | 2 |
| [`test_round3.py`](tests/test_round3.py) | 12 |
| [`test_selection_bh.py`](tests/test_selection_bh.py) | 2 |
| [`test_stats.py`](tests/test_stats.py) | 4 |
| [`test_tether_bfs.py`](tests/test_tether_bfs.py) | 4 |
| [`test_tether_universe.py`](tests/test_tether_universe.py) | 6 |

</details>

## Website

- **Backtest auditor:** upload daily returns to get deflated Sharpe, bootstrap range, overfitting probability, later-block checks and cost stress.
- **Live order book:** the C++ engine compiled to WebAssembly, with a heatmap and a device benchmark.
- **Pair desk:** paper backtests on daily NSE closes from Yahoo Finance. If prices cannot load, it shows a labelled synthetic demo. It is not trading advice.

```bash
cd web
npm install
npm test        # audit maths against values from the Python code
npm run build
```

The price endpoint in `api/` runs on Vercel, not in the local Vite server.

## Reproduce the study

```bash
pip install -e .
python -m jodicheck.data.fetch          # downloads prices into data_cache/
PYTHONPATH=src python -m jodicheck.study
PYTHONPATH=src python -m jodicheck.health_test
python scripts/make_charts.py
PYTHONPATH=src pytest
```

## Limits

- **Survivorship bias:** the stock list is companies that are large today, which flatters results.
- **One data source:** Yahoo Finance, only partly checked.
- **Small sample:** 17 development windows.
- **Estimated costs,** not a specific broker's rates.
- **No real money** has been traded.
- VEDL and TMPV are excluded; reasons are in `config.yaml`.

## Project map

```text
src/jodicheck/   data, strategies, backtest, statistics
engine/          C++ order books, tests, benchmarks, WebAssembly API
hw/              Verilog sources and testbench
web/             React website and backtest auditor
api/             daily price endpoint
tests/           Python tests
results/         saved outputs of each run
record_chain/    where the scheduled job seals daily records
docs/            paper, charts and screenshots
```

## Read more

[Paper](docs/paper/JodiCheck_paper.pdf) · [Design decisions](DECISIONS.md) · [Status](STATUS.md) · [Audit report](docs/ROUND3_REPORT.md) · [Questions and answers](DEFENCE.md)

Labels: **REAL** is built from market data, **SYNTHETIC** is a planted-answer or random workload, **SIMULATED** is simulated.

## Licence

MIT. See [LICENSE](LICENSE).
