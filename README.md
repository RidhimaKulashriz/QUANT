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

## Sharpe by method (REAL, development period)

```mermaid
xychart-beta
  x-axis [Distance, "OU bands", PCA, "Engle-Granger", Copula, Kalman]
  y-axis "Sharpe" -0.7 --> 0.6
  bar [0.46, 0.08, -0.11, -0.26, -0.31, -0.57]
```

## Fast book latency in nanoseconds (SYNTHETIC)

```mermaid
xychart-beta
  x-axis [p50, p90, p99, "p99.9"]
  y-axis "ns" 0 --> 700
  bar [114, 225, 408, 603]
```

## Mistakes that changed the results

- **Hedge sizing.** Fixing it cut the distance method's Sharpe from 0.85 to 0.46.
- **Copula signal.** The first version ranked prices, not returns. After the fixes its Sharpe went from 0.29 to −0.31.
- **Holdout.** It is **void**. None of its results are cited, and no out-of-sample claim is made.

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

Two C++ implementations in `engine/`:

- `book.hpp`: a simple reference book.
- `fast_book.hpp`: a 256-tick window, preallocated node pool, open-addressing index and a FIFO queue per price level. No heap allocations in the timed loop.

The fast book is checked against the reference step by step. To run the large version:

```bash
cd engine
g++ -std=c++20 -O2 -Iinclude src/book.cpp src/fast_book.cpp tests/test_fast_book.cpp -o /tmp/diff && /tmp/diff 5000
```

Latency was measured on a synthetic workload (10% cancels, 70% resting, 20% aggressive), not a market replay.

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
