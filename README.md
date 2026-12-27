# QUANT — JodiCheck

JodiCheck is a research project on **pairs trading** in Indian equities. It asks one narrow question: when two stocks have moved together in the past, do they keep moving together, and would a fixed, rule-based strategy on those pairs have made money after realistic costs?

It is built to be checked, not sold. Every number comes from code in this repo, every decision is logged, and results are reported whatever they are.

> **Education and research only. Not investment advice.** The app does not recommend trades, and nothing here is a prediction.

---

## Status at a glance

| Part | Status |
|---|---|
| Data pipeline (live Yahoo Finance download, DuckDB cache, data checks) | Built, run on real data |
| Six pair-trading methods | Built, tested, run in the development study |
| Shared signal rule, walk-forward backtest, costs | Built, tested |
| Luck and robustness tests (bootstrap, random timing, DSR, SPA, PBO) | Built, run |
| Health label and its test | Built, run. **Does not validate** (see Results) |
| Holdout (last 252 days) | **Void.** Run on buggy code. Not reported as a finding |
| Out-of-sample protocol | **Draft.** Thresholds not yet approved |
| Sealed daily record (hash chain, encrypted, delayed reveal) | Built and tested in a temp directory. **Not started on the real chain** |
| Streamlit app (7 pages) | Built, renders with no errors in automated checks |
| Risk controls (vol target, caps, kill switch) | Configured in `config.yaml`. **Not yet applied or tested in the study** |
| Tier 3–4 methods, extra luck tests | Not started |

---

## Repository layout

```
app.py                  Streamlit entry point:  streamlit run app.py
config.yaml             Every rule in one place: sectors, selection, backtest, costs, risk, luck, record
verify.py               Standalone checker for the sealed record chain
src/jodicheck/
  data/                 Yahoo Finance fetch, DuckDB store, data-quality checks, synthetic generator
  stats/                Cointegration (Engle-Granger, Johansen), Kalman, HMM, GARCH, OU, stationarity, BH correction
  strategies/           Six methods: distance, engle_granger, kalman, ou_bertram, copula, pca
  backtest/             Signal engine (vectorised and event-driven), walk-forward windows, portfolio runner
  luck.py               Block bootstrap, random timing, Deflated Sharpe, SPA, PBO (CSCV)
  metrics.py            Return, volatility, Sharpe, Sortino, drawdown, beta, VaR and ES
  health.py             Health label (4 points) and CUSUM break detection
  health_test.py        Does the health label predict cointegration? Writes results/health_test.json
  study.py              Full development study and holdout lock. Writes results/study.json
  record/               Sealed daily record: build, encrypted publish, delayed reveal
  app/                  Streamlit pages, plain-language text, cached data access, safety guard
tests/                  81 tests (lookahead, hand-calculated trade, costs, BH, luck tools, record and truncation, copula densities, SPA, health-warning lift, safety, reproducibility)
results/                Study output, health-test output, freeze manifest, void-holdout note, draft protocol
DECISIONS.md            Numbered decisions (D1–D60) with reasons. Read this before trusting any number
.github/workflows/      CI (tests), daily record, daily reveal
Dockerfile              Container for the app (port 8501)
```

---

## How the method works

1. **Universe.** Stocks are grouped into sectors in `config.yaml`. Pairs are only formed inside a sector.
2. **Pair selection.** On the most recent 504 trading days, each candidate pair is tested for cointegration with Engle-Granger. Pairs are sorted by p-value, and a Benjamini-Hochberg step-up correction is applied across all candidates. At most 5 pairs are held per window, and each stock appears in at most 2.
3. **Spread and z-score.** Each pair's spread is z-scored with a rolling window of 2 × the pair's half-life, clamped to 20–90 days.
4. **One shared signal rule** for all six methods:
   - enter a long or short spread at |z| ≥ 2;
   - exit at z = 0;
   - stop out at |z| ≥ 4;
   - time stop at 3 half-lives;
   - after a stop, wait until |z| < 2 before re-entering.
   Signals are formed at the close on day t and traded at day t+1.
5. **Portfolio.** Equal capital across the pairs held in a window. Unused slots earn zero.
6. **Walk-forward.** Pairs are re-selected every 126 trading days, using only data available up to that point.
7. **Costs.** Brokerage, exchange charges, GST at 18% on brokerage and exchange charges, stamp duty on buys, STT on sells, and 0.05% slippage per side. Costs are modelled on share prices; futures basis is ignored.

### The six methods

| Name | What it does |
|---|---|
| `distance` | Normalised-price distance between the two stocks (Gatev-style). The baseline |
| `engle_granger` | Hedge ratio from a regression; spread is the residual |
| `kalman` | Time-varying hedge ratio via a Kalman filter. Q and R are fitted by EM on training data only |
| `ou_bertram` | Ornstein-Uhlenbeck fit, with Bertram-style entry bands from a 20,000-step simulation |
| `copula` | Ranks the test values against the training distribution (ECDF), so no future data enters the ranks |
| `pca` | Principal components fitted on training returns only; the spread is the cumulated residual |

The HMM and GARCH modules exist, but they are not wired into the study. See D21.

---

## Data, and what it can and cannot tell you

- **Synthetic data** is generated, made up, and labelled as such. It is the main runnable path for tests and demos.
- **Real data** is a live download of adjusted closes from Yahoo Finance, from 2015-01-01 to 2026-12-24. The download log is in `results/fetch_log.json`.
- **Survivorship bias.** The ticker list in `config.yaml` is a set of names that are liquid today. Stocks that were delisted, merged or became illiquid since 2015 are not in it. This biases every backtest result upward, and the real results are probably weaker.
- **Corporate actions.** Automatic flags catch possible splits and extreme moves. They are checked by hand, not auto-corrected.

### Universe decisions

| Ticker | Decision | Reason |
|---|---|---|
| VEDL | Excluded permanently (`manual_exclude` in `config.yaml`) | 1:1 demerger into four companies, ex-date 2026-04-30 (NSE circular 49/2026). The −64.9% move is a price reset, not a loss. No continuous series exists |
| IDFCFIRSTB | Excluded | 7.1% missing days; the history was cut by a merger |
| LTM (formerly LTIM / LTI) | Excluded by the 2% missing-day rule | Listed July 2016, so early panel days count as missing. The rule is unchanged |
| TATAMOTORS | Removed, pending a choice | Split into TMPV.NS (passenger vehicles, history back to 2015) and TMCV.NS (commercial vehicles, history only from Nov 2025). Not yet decided |
| LTIM → LTM, BAJAJAUTO → BAJAJ-AUTO, NALCO → NATIONALUM | Renamed | Confirmed on Yahoo Finance |

The final study universe has **50 stocks**, plus the ^NSEI benchmark column.

---

## Results (development period only)

The development study has 17 walk-forward windows. The holdout is void (see below), so no holdout result is reported.

Sharpe ratio, development data, default settings, final 50-stock universe (after the audit fixes, see STATUS.md):

| Method | Sharpe | Trades | Total return, 0× costs | Total return, 1× costs | DSR probability | Random-timing p |
|---|---|---|---|---|---|---|
| Distance | 0.729 | 166 | 60.5% | 48.2% | 0.559 | 0.001 |
| PCA | 0.297 | 161 | 25.9% | 17.3% | 0.131 | 0.050 |
| Copula | 0.007 | 122 | 5.3% | -0.8% | 0.025 | 0.462 |
| Kalman | 0.001 | 172 | 7.3% | -1.1% | 0.024 | 0.059 |
| Engle-Granger | -0.272 | 167 | -6.0% | -13.2% | 0.003 | 0.285 |
| OU (Bertram) | -0.499 | 256 | 0.9% | -10.9% | 0.000 | 0.349 |

- **SPA test** (distance as the benchmark, five challengers): p = 1.00. No challenger beats the distance baseline.
- **PBO** (probability of backtest overfitting, 252 splits, 15 trials): 0.17.
- **DSR** is the probability that the true Sharpe is above zero after correcting for the 15 trials logged. Distance gives 0.56, which is well short of the usual 0.95 bar.
- **Trade counts** include positions force-closed at the end of a test window. Before the audit these were dropped from the trade list.
- **Sensitivity.** Between audit rounds the numbers moved. The PCA Sharpe changed because it had been fitted with the index in its basket. The copula Sharpe changed because of the density fix. The method ranking is not stable across these changes, so treat it as provisional.

### Health label test

The health label scores each pair 0–4 on recent stability. The test asks whether a Healthy label predicts that a pair stays cointegrated over the next 126 days. Labels are assigned every 63 days on development data only.

- Pairs labelled Healthy stayed cointegrated at a rate of **0.098** (n = 61).
- Pairs labelled Broken stayed at **0.088** (n = 533).
- Difference +0.010, p = 0.79.

**The label does not separate the two groups.**

**The warning flag has no skill.** About 91% of pair-windows in this sample lose cointegration within 126 days. A flag that fires on almost everything therefore has high precision for that reason alone. The correct comparison is lift against the base rate: 0.909 precision against a base rate of 0.909, a lift of 1.00 (p = 0.85). An earlier version of this README said the flag predicts breaks. That claim was false and is withdrawn.

## Holdout: void

The last 252 trading days were locked and run once, before three bugs were fixed:

1. The Benjamini-Hochberg step-up rule was wrong, so pair selection did not match the spec.
2. Copula ranks were computed inside the test window (lookahead).
3. PCA loadings were fitted on the test window (lookahead).

The holdout is marked **void**. It is kept only as a regression check, and no performance from it is reported. See `DECISIONS.md` D56 and `results/holdout_void_note.json`.

---

## Out-of-sample plan

A valid out-of-sample test needs data that arrives after the code is frozen.

- **Freeze.** `results/freeze_manifest.json` hashes every code, test, config, dependency and CI file, plus the data snapshot checksum. The tree hash is `0391397c…`, and the data checksum is `96144faf…`.
- **Protocol.** `results/oos_protocol_DRAFT.md` is a **draft**. Its thresholds are proposals and are not locked. It sets out the primary metric (net-of-cost Sharpe with a bootstrap interval, benchmark-adjusted with SPA or Reality Check), the minimum evaluation length, and alpha-spending for sequential looks.
- **Before any new test:** purged and embargoed walk-forward (or CPCV) on development data, with PBO and DSR computed there.
- **Then:** shadow or paper trading on the frozen rules, with a sealed daily record. Micro-live only after that.

No out-of-sample claim is made until that process completes.

---

## Sealed record

Each weekday at 19:00 IST, `record/build.py` writes one record to a hash chain. A record holds the date, the data checksum, the rule version, and the pairs chosen with their z-scores, health labels and hedge ratios. Each record is linked to the one before it by SHA-256. A copy is encrypted with Fernet, using a key held as the GitHub secret `JODICHECK_RECORD_KEY`. The key is never stored in the workspace.

The encrypted copy is decrypted and published 31 days later by `record/reveal.py` (daily at 03:00 UTC). Existing reveals are never overwritten.

Anyone with the key can check the chain:

```bash
python verify.py --key "$JODICHECK_RECORD_KEY"
```

The verifier fails if any record is edited or deleted. Tests cover both cases.

**Status:** the build, reveal and verify steps were tested end to end in a temporary directory. The real chain has not been started. That waits until the code is frozen and the key is set as a secret (D59).

---

## Risk controls

`config.yaml` sets a 15% annual volatility target for the book, a 25% per-stock cap, a 50% per-sector cap, and a 20% drawdown kill switch. Equal-risk weighting is on. **These are configured but not yet applied or tested in the development study.** Until they are, the results above are for equal-capital pairs with no risk overlay.

---

## Costs

| Item | Default |
|---|---|
| Brokerage | 0.03% per side |
| Exchange charges | 0.002% per side |
| GST | 18% on brokerage and exchange charges |
| Stamp duty | 0.015% on buys |
| STT | 0.05% on sells |
| Slippage | 0.05% per side |

All of these are in `config.yaml`. Set your own broker's rates there. `futures_lot_size` is left at 0, because the project does not guess lot sizes.

---

## Running it

```bash
pip install -r requirements.txt

# Tests
pytest

# Refresh the price cache FIRST. The database is git-ignored, so a fresh clone has none.
# Without it the study and health test stop with a clear message.
PYTHONPATH=src python -m jodicheck.data.fetch

# Development study (writes results/study.json)
PYTHONPATH=src python -m jodicheck.study

# Health-label test (writes results/health_test.json)
PYTHONPATH=src python -m jodicheck.health_test

# Refresh the price cache (writes data_cache/ and results/fetch_log.json)
PYTHONPATH=src python -m jodicheck.data.fetch

# App
streamlit run app.py
```

Docker:

```bash
docker build -t jodicheck .
docker run -p 8501:8501 jodicheck
```

Python 3.12 or 3.13. The exact pins are in `requirements.txt`.

---

## Limits

- One sample period, one ticker list, and one set of default parameters. This is not a forecast.
- Survivorship bias is present, and it flatters the results.
- The universe was adjusted after the first results were seen. The sensitivity is reported above.
- The health label does not work as a predictor on this data.
- The SPA test is a simplified Hansen version. The full studentised bootstrap is not implemented (D33).
- GARCH and the HMM regime filter are not wired into the study (D21).
- Risk controls are not yet applied or tested.
- Taxes are not modelled.
- Futures basis is ignored: share prices stand in for futures.

---

## Decisions

Every decision, with the reasons and the mistakes that were corrected along the way, is in [`DECISIONS.md`](DECISIONS.md). The most important ones:

- **D32** Deflated Sharpe. Units fixed to daily values; an earlier version gave 0.0 for everything.
- **D37** The health-label test is reported whatever the result.
- **D56** The holdout is void.
- **D57** The health label does not validate.
- **D58** Universe changes and the VEDL exclusion.
- **D59** The sealed record chain is not started.
- **D60** Freeze and out-of-sample protocol.

---

## What surprised me

_(Left blank for the author.)_

## What failed

_(Left blank for the author.)_

---

## Licence

_(To be decided.)_
