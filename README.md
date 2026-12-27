# JodiCheck: do pairs of stocks that move together keep moving together?

JodiCheck is a research project. It asks a simple question about Indian listed companies: if two stocks have moved together in the past, does that pattern hold up well enough to trade on, and does it survive real trading costs?

**Short answer so far:** one simple method (the "distance" method) shows a result that stands out from random timing. Nothing shows that we can predict which pairs will break. Read the sections below for the details, the limits, and what is still unproven.

> This is not trading advice and makes no promise of profit. Every number here comes from historical data and is labelled as real or simulated.

---

## The idea in one picture

Two stocks that usually move together can drift apart. A "pair trade" bets that the gap will close again. JodiCheck tests that bet honestly, using only information that was available at the time.

```
   price of stock A ───────╲      ╱──────
                            ╲    ╱
   price of stock B ─────────╲──╱───────     When the gap between them grows wide,
                              ╲╱           the method bets that it will close.
                       gap:  ▲ wide         The test asks: did it close, after costs?
```

---

## What the project checks

| Question | Plain-language answer | Where to look |
|---|---|---|
| Does the result survive trading costs? | Only the distance method stays positive at the default cost, and even it falls as costs rise. | Chart 1 |
| Is the result better than luck? | Only the distance method beats random timing (p ≈ 0.001). The others do not. | Charts 2 and 3 |
| Does a "Healthy" label predict which pairs keep working? | No. Healthy pairs survive at 9.8%, Broken pairs at 8.8%. The difference is noise. | Chart 4 |
| Does the warning flag add information? | No. It warns on 90.9% of pairs, the same share that break anyway. Its lift is 1.000. | Chart 4 |

---

## Results

### 1. Costs: how much of the result is left after trading costs?

![Total return as costs rise](docs/charts/01_cost_sweep.png)

Costs are applied as a multiple of the default. Every method is worse as costs rise. The distance method is the only one that stays clearly positive at the default cost (the development total return is 45%).

### 2. Risk-adjusted return, and the luck check

![Sharpe ratio by method](docs/charts/02_sharpe_by_method.png)

The Sharpe ratio measures return for each unit of risk. The label "DSR" is the deflated Sharpe ratio: the chance that the result is real after correcting for the fact that we tried 15 settings. A DSR of 0.95 or more is the usual bar. The distance method reaches 0.68, which is **below** that bar. So the result is encouraging but not confirmed.

### 3. Random timing: could the same bets, at random dates, do as well?

![Random timing test](docs/charts/03_random_timing_null.png)

The grey bars show what happens when we shift each strategy's trades to random dates. The coloured line is the real strategy. Only the distance method sits far to the right of its grey bars, which means its timing carries information.

### 4. Health labels and warnings: the negative result

![Health labels and warning check](docs/charts/04_health_negative_result.png)

We also tested whether the project's "Healthy / Weakening / Broken" labels predict which pairs will still be linked 126 trading days later. They do not. The warning flag is no better than guessing that most pairs break. We are reporting this plainly because it is the most important limit of the current work.

### 5. What the development period looked like

![Equity curves](docs/charts/05_equity_dev.png)

---

### 6. Synthetic universe with known answers (SYNTHETIC)

We planted 15 true pairs, 15 fake pairs and 15 pairs that break at day 600, then asked the plain cointegration test what it finds. Because we wrote the answers in, we can count its misses and false alarms exactly.

![Synthetic universe detection](docs/charts/06_universe_detection.png)

- Default setting (spread persistence 0.97): the test flags only 12% of true pairs, and 6% of fake pairs are false alarms, close to the 5% level it is set to.
- Faster setting (persistence 0.90): it flags 57% of true pairs and 66% of broken pairs before their break.
- Detection delay is not reported as a finding: the test rarely flags pairs before the break, so the delay figure says little.

### 7. Bond Fragility Score: does it beat the simple baselines? (SYNTHETIC, negative result)

The score estimates the chance that a pair which is linked today breaks within 126 trading days. We fit it on the first part of the synthetic history and scored it on the later part. The baselines are the plain base rate and the cointegration p-value alone. We checked each part: break labels come from the planted break dates, features use past data only, and a pair-level bootstrap gives the confidence intervals.

![Bond Fragility Score calibration](docs/charts/07_bfs_calibration.png)

| Setting | Test breaks | Score (Brier) | Base rate | p-value only |
|---|---|---|---|---|
| Faster spreads (persistence 0.90) | 59 of 890 | 0.0617 | 0.062 | 0.0618 |
| Default spreads (persistence 0.97) | 6 of 287 | 0.0233 | 0.0208 | 0.0207 |

Lower is better. **The score does not clearly beat the baselines.** Under the faster setting it is level with the base rate: the 95% interval for its Brier advantage over the base rate runs from about −0.0006 to +0.0001, so the advantage is not distinguishable from zero. Under the default setting it is worse than the base rate. There are too few breaks in the default setting for a useful test.

Two things we found on the way:
- A label based on the test's own verdict (did the pair stop passing the test?) was wrong. It fired on pairs that never broke, because the test has low power on these spreads. We dropped it from fitting and kept it only as a check.
- The planted-break label is the one used. It is only available in synthetic data. On real data no such label exists, so the score cannot be validated there yet.

## What surprised me

- **The simplest method was the best one.** The distance method (match stocks by how closely their normalised prices track each other) beat the more elaborate methods: the Kalman filter, copulas, PCA and the Ornstein-Uhlenbeck bands. More machinery did not help here.
- **The earlier numbers were wrong, and fixing them moved the picture.** Before the audit fixes, the distance method's development Sharpe was 0.73. After fixing bugs in the copula maths, the Kalman smoother, the z-score scale, the hedge sign and the statistical test, it is 0.85. Several other methods got worse. Fixing bugs can move a result in either direction, so a single good-looking number should not be trusted.
- **A test that says "not rejected" can be an artifact.** Under the corrected resampling rule, a clearly bad method alone gets p ≈ 0.47. That is not evidence the method works. It is a weakness of that test on small samples, so we report it that way.
- **A nice-looking warning flag can have zero skill.** Its precision (90.9%) looked decent until we compared it to the base rate of breaks, which is also 90.9%.

## What failed

- **Predicting breaks.** The Healthy label does not separate pairs that survive from pairs that break (difference +1.0 points, p = 0.79). The warning flag has lift 1.000 (p = 0.85). We have not found a working break predictor.
- **Engle-Granger, Kalman hedge and OU bands** lose money in the development period at the default cost. The Kalman hedge is negative even with no costs.
- **The old holdout test is void.** An early run used the holdout data before the method was frozen, so its numbers cannot be used as a finding. We have not reported them as one.
- **A strong result is not yet confirmed.** The distance method's DSR is 0.68, below the 0.95 bar, and it has been tested only on past data. The prospective out-of-sample protocol is drafted but has not been run.
- **Two earlier bugs produced invalid numbers** (a copula look-ahead leak and a PCA look-ahead leak). Those numbers have been removed from the results.

---

## Honest limits

- **Survivorship bias.** The stock list is a set of names that are large today. Companies that were removed from the index, or that failed, are not in it. This flatters every result.
- **One data source.** Prices come from Yahoo Finance and are adjusted closes. Errors in that source are not independently checked.
- **Small sample.** The development period has 17 windows. Results from so few windows are noisy.
- **Costs are estimates.** Brokerage, STT, stamp duty, GST and slippage are set to reasonable defaults, not to what a particular broker charges.
- **Not a live test.** Nothing here has traded real money. The next stage is shadow trading on live prices, under a protocol fixed in advance.
- **VEDL is excluded permanently.** The reason is recorded in `config.yaml`. Its price history is not adjusted.

---

## How to reproduce

```bash
pip install -e .
python -m jodicheck.data.fetch        # downloads prices into data_cache/ (git-ignored)
PYTHONPATH=src python -m jodicheck.study
PYTHONPATH=src python -m jodicheck.health_test
python scripts/make_charts.py          # draws the charts in docs/charts/ from saved results only
PYTHONPATH=src pytest                  # 106 tests (2 skipped without the price database)
python verify.py record_chain --key <key>   # checks the sealed record chain
```

Results are written to `results/`. The file `results/study.json` holds every number quoted above. The charts read only from saved files, so they cannot drift from the results.

## Project files

| Path | What it holds |
|---|---|
| `src/jodicheck/` | Code: data, strategies, backtest, statistics, the app |
| `tests/` | 96 tests, including checks against hand calculations and known answers |
| `results/` | Saved outputs of each run |
| `docs/charts/` | Charts used in this README |
| `DECISIONS.md` | Every design decision, numbered |
| `STATUS.md` | What is built, what is tested, and what is not done |
| `config.yaml` | Stock list, costs and thresholds |

## Licence

This project is released under the MIT Licence. The price data belongs to its providers and is not redistributed in this repository. Anyone may use or adapt the code, provided the copyright notice is kept. The software is provided without warranty of any kind, and nothing in it is financial advice.
