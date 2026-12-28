# JodiCheck

**Do stocks that move together keep moving together, and can you trade it after costs?**
A pairs-trading research study on Indian listed companies, with a C++ order book and an interactive website that audits backtests.

![Two stocks drift apart and the gap closes](docs/visual/idea_animation.svg)

## The answer

One method, the **distance** method, beat random timing (p = 0.03). Its **deflated Sharpe ratio is 0.37, below the 0.95 bar**, so I do not claim an edge.

| | Result | Data |
|---|---|---|
| Distance method, Sharpe after costs | 0.46 (bootstrap interval −0.15 to 1.05) | REAL, development period |
| Total return at default / 3× costs | 12.5% / 5.2% | REAL |
| Fast order book throughput | 5.8M operations a second (median of 5 runs) | SYNTHETIC |
| Latency p50 / p99 / p99.9 | 114 / 408 / 603 ns, timer cost included | SYNTHETIC |
| Fast book against reference book | 5,000 seeds × 2,000 steps, no mismatches | SYNTHETIC |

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

## Read more

[Paper](docs/paper/JodiCheck_paper.pdf) · [Design decisions](DECISIONS.md) · [Status](STATUS.md) · [Audit report](docs/ROUND3_REPORT.md) · [Questions and answers](DEFENCE.md)

Labels: **REAL** is built from market data, **SYNTHETIC** is a planted-answer or random workload, **SIMULATED** is simulated.

## Licence

MIT. See [LICENSE](LICENSE).
