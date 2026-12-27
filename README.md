# JodiCheck: do pairs of stocks that move together keep moving together?

JodiCheck is a research project about Indian listed companies. It asks a simple question: if two stocks have moved together in the past, does that pattern last well enough to trade on, once trading costs are paid?

**Short answer so far:** one simple method (the "distance" method) does better than random timing. Its result is not yet confirmed: its deflated Sharpe ratio is 0.37, below the 0.95 bar. Nothing we tested can tell in advance which pairs will break. Everything is historical, and nothing has been traded with real money.

> This is not trading advice and makes no promise of profit. Every number is labelled REAL (built from market data), SYNTHETIC (planted-answer simulation) or SIMULATED. The main results use the REAL development period (2015 to late 2025). The last 252 trading days were set aside as a holdout, which is now void, so no out-of-sample claim is made.

---

## The idea in one picture

![Two stocks drift apart and the gap closes](docs/visual/idea_animation.svg)

![How each result is produced](docs/visual/readme/pipeline.svg)

Two stocks that usually move together can drift apart. A "pair trade" bets that the gap will close again. JodiCheck tests that bet honestly, using only information that was available at the time.

---

## Results at a glance

| Question | Plain answer | Chart |
|---|---|---|
| Does the result survive trading costs? | Only the distance method has a meaningful positive return after costs (12.5% total, default costs). It falls as costs rise. | 1 |
| Is the result better than luck? | Only the distance method beats random timing, at the 5% level (p = 0.03). | 3 |
| Is the result confirmed? | No. Its deflated Sharpe is 0.37; the bar is 0.95. The bootstrap interval for its Sharpe runs from −0.15 to 1.05, which includes zero. | 2 |
| Do "Healthy" labels predict which pairs keep working? | No. Healthy pairs stayed linked 9.8% of the time; Broken pairs 8.8%. The gap is noise (p = 0.79). | 4 |
| Does the warning flag add information? | No. Warned pairs broke 90.9% of the time, the same share as all pairs. | 4 |

### Table of methods (REAL, development period)

| Method | Sharpe before hedge fix | Sharpe now | Total return now (default cost) | Trades |
|---|---|---|---|---|
| Distance | 0.85 | **0.46** | 12.5% | 61 |
| OU bands | 0.08 | 0.08 | 1.7% | 81 |
| Engle-Granger | −0.26 | −0.26 | −9.9% | 62 |
| Kalman hedge | −0.57 | −0.57 | −19.3% | 58 |
| PCA | 0.10 | −0.11 | −6.9% | 60 |
| Copula | 0.29 | −0.31 | −7.6% | 60 |

The "before" column is from before the hedge sizing fix. The copula's "now" value also reflects the later change to returns. Earlier numbers are kept in `results/before_hedge_fix/` and `results/before_copula_returns_study.json`. Each change is logged in `DECISIONS.md`.

---

## 1. Costs: how much is left after trading costs?

![Total return by method at 0x, 1x, 2x and 3x costs](docs/visual/readme/costs.svg)

Costs are shown as a multiple of the default. Every method gets worse as costs rise. The distance method stays positive at 1× costs (12.5%) and 2× costs (8.9%), and is still positive at 3× (5.2%).

## 2. Risk-adjusted return, and the luck check

![Deflated Sharpe probability against the 0.95 bar](docs/visual/readme/scorecard.svg)

The Sharpe ratio is return per unit of risk. The deflated Sharpe ratio (DSR) is the chance the result is real after allowing for the 15 settings we tried. The usual bar is 0.95. The distance method reaches 0.37, so the result is weaker than it first looked and is not confirmed.

## 3. Random timing: could the same bets, at random dates, do as well?

![Histogram of random-timing results with the real strategy marked](docs/visual/readme/timing_null.svg)

The grey bars show what happens when each strategy's trades are moved to random dates. The coloured marker is the real strategy. Only the distance method sits clearly to the right of its grey bars, so its timing carries some information. That is weak evidence, not proof.

## 4. Health labels and warnings: the negative result

![Stay rate by health label](docs/visual/readme/health.svg)

We tested whether the project's "Healthy / Weakening / Broken" labels predict which pairs are still linked 126 trading days later. They do not. The warning flag is no better than guessing that most pairs break. This is the most important limit of the current work.

## 5. What the development period looked like

![Equity curves](docs/charts/05_equity_dev.png)

## 6. A simulated market with known answers (SYNTHETIC)

We planted 15 true pairs, 15 fake pairs and 15 pairs that break at day 600, then ran the plain cointegration test. Because we wrote the answers in, we can count its misses and false alarms exactly.

![Share of planted pairs flagged](docs/visual/readme/detection_synthetic.svg)

- Default setting (spread persistence 0.97): the test flags 12.5% of true pairs and 6.0% of fake pairs. The 6% false-alarm rate is close to the 5% it is set to.
- Faster setting (persistence 0.90): it flags 57% of true pairs and 66% of breaking pairs.

## 7. Bond Fragility Score: does it beat the simple baselines? (SYNTHETIC, negative result)

The score estimates the chance that a linked pair breaks within 126 trading days. We fitted it on the earlier part of the simulated history and scored it on the later part. The baselines are the plain base rate and the cointegration p-value alone.

![Bond Fragility Score calibration](docs/charts/07_bfs_calibration.png)

| Setting | Test breaks | Score (Brier, lower is better) | Base rate | p-value only |
|---|---|---|---|---|
| Faster spreads (persistence 0.90) | 59 of 890 | 0.0617 | 0.0620 | 0.0618 |

**The score does not clearly beat the baselines.** Its advantage over the base rate has a 95% interval from about −0.0006 to +0.0001, which includes zero. Under the default setting there are only 6 breaks in the test period, too few for a useful test.

## 8. A break alarm that is not yet trustworthy (SYNTHETIC)

![E-value alarm](docs/charts/08_evalue_alarm.png)

We built an alarm for "this pair has broken", using an e-process: a running score designed to rarely fire while nothing changes. The design promises at most a 5% false-alarm rate, but only when the model's parameters are known. With parameters estimated from 250 days of history, the false-alarm rate rises to about 18%. On simulated data the alarm caught 86% of planted breaks, with a median delay of 137 days. We report this limitation rather than hide it.

---

## What surprised me

- A single bug in how the trade size was set (hedge sizing) moved the best method's Sharpe from 0.85 to 0.46. Small-looking mistakes in position sizing matter more than the choice of signal.
- The copula, which looked positive before the hedge fix, turned negative after the signal was changed to use returns. It was never a good method; the earlier result was partly an artifact.
- Two methods had positive returns at default costs (distance and OU bands), but only the distance method beat random timing, and only at p = 0.03. Headline returns alone would have overstated the result.

## What failed

- The "Healthy" label did not predict survival. It is shown here as a negative result, not as a feature.
- The Bond Fragility Score did not beat the base rate.
- A label based on the test's own verdict was wrong. It fired on pairs that never broke, because the test has low power on these spreads.
- Our first copula ranked prices, not returns. Out-of-range prices pinned the signal flat, so we switched to returns.
- The original holdout test was run once and is now **void**. Its results are not cited anywhere.

## Honest limits

- **Survivorship bias.** The stock list is made of companies that are large today. Companies that were removed or failed are not in it, which flatters every result.
- **One data source.** Prices come from Yahoo Finance (adjusted closes). Errors in that source are not independently checked. A check of the 8 largest daily moves (25% or more) matched news reports. Smaller moves and price levels are not yet checked.
- **Small sample.** The development period has 17 windows. Results from so few windows are noisy.
- **Costs are estimates.** Brokerage, STT, stamp duty, GST and slippage are set to reasonable defaults, not a particular broker's rates.
- **Not a live test.** Nothing has traded real money. The next stage is paper trading on live prices under a protocol fixed in advance.
- **Excluded stocks.** VEDL is excluded permanently, and TMPV is excluded because of a 40% price break in its history. The reasons are in `config.yaml`. Price histories are not adjusted to hide the breaks.

---

## How to reproduce

```bash
pip install -e .
python -m jodicheck.data.fetch          # downloads prices into data_cache/ (git-ignored)
PYTHONPATH=src python -m jodicheck.study
PYTHONPATH=src python -m jodicheck.health_test
python scripts/make_charts.py           # draws the charts from saved results only
python scripts/build_readme_visuals.py  # draws the animated SVGs in docs/visual/readme/ from saved results
PYTHONPATH=src pytest                   # full test suite
```

Results are written to `results/`. `results/study.json` holds every number quoted above.

## Visual gallery

Every picture below was made from files in this repository. The label on each one matches the label on the page it comes from.

### Charts (static images)

| Chart | What it shows | Label |
|---|---|---|
| ![Costs](docs/charts/01_cost_sweep.png) | Total return at 0x, 1x, 2x and 3x trading costs | REAL |
| ![Sharpe](docs/charts/02_sharpe_by_method.png) | Risk-adjusted return of each method | REAL |
| ![Random timing](docs/charts/03_random_timing_null.png) | Random-timing null against the real strategy | REAL |
| ![Health](docs/charts/04_health_negative_result.png) | Stay rate by health label (a negative result) | REAL |
| ![Equity](docs/charts/05_equity_dev.png) | Equity curves, development period | REAL |
| ![Universe](docs/charts/06_universe_detection.png) | Share of planted pairs flagged | SYNTHETIC |
| ![BFS](docs/charts/07_bfs_calibration.png) | Bond Fragility Score calibration | SYNTHETIC |
| ![E-value](docs/charts/08_evalue_alarm.png) | E-value break alarm | SYNTHETIC |

### Diagrams and animations (SVG)

| Graphic | What it shows | Label |
|---|---|---|
| ![Idea](docs/visual/idea_animation.svg) | Two stocks drift apart and close the gap (illustration) | Illustration |
| ![Pipeline](docs/visual/readme/pipeline.svg) | How each result is produced | — |
| ![Costs](docs/visual/readme/costs.svg) | Total return by method at 0x to 3x costs | REAL |
| ![Scorecard](docs/visual/readme/scorecard.svg) | Deflated Sharpe probability against the 0.95 bar | REAL |
| ![Timing](docs/visual/readme/timing_null.svg) | Random-timing histogram with the real strategy marked | REAL |
| ![Health](docs/visual/readme/health.svg) | Stay rate by health label | REAL |
| ![Detection](docs/visual/readme/detection_synthetic.svg) | Share of planted pairs flagged | SYNTHETIC |

### Live pages (2D and 3D, screenshots)

Each live page is in `site/`. The screenshot is taken by the scripts in `scripts/`. The 3D views load Three.js 0.160.0 from a pinned CDN address only when asked, and each has a 2D fallback.

| Page | Desktop view | Phone view | Label |
|---|---|---|---|
| First scene, pair that holds and breaks (`site/index.html`) | ![](docs/visual/index_desktop.png) | ![](docs/visual/index_phone.png) | SYNTHETIC |
| Constellation (`site/constellation.html`) | ![](docs/visual/constellation_desktop.png) | ![](docs/visual/constellation_phone.png) | SYNTHETIC |
| Luck Machine (`site/luck_machine.html`) | ![](docs/visual/luck_machine_desktop.png) | ![](docs/visual/luck_machine_phone.png) | REAL (development) |
| Parameter Terrain (`site/parameter_terrain.html`) | ![](docs/visual/parameter_terrain_desktop.png) | ![](docs/visual/parameter_terrain_phone.png) | REAL (development) |
| Spectrum (`site/spectrum.html`) | ![](docs/visual/spectrum_desktop.png) | ![](docs/visual/spectrum_phone.png) | REAL (development) |
| Strategy Graveyard (`site/strategy_graveyard.html`) | ![](docs/visual/strategy_graveyard_desktop.png) | ![](docs/visual/strategy_graveyard_phone.png) | REAL (development) |
| Autopsy (`site/autopsy.html`) | ![](docs/visual/autopsy_desktop.png) | ![](docs/visual/autopsy_phone.png) | SYNTHETIC |
| Symbol Atlas (`site/symbol_atlas.html`) | ![](docs/visual/symbol_atlas_desktop.png) | ![](docs/visual/symbol_atlas_phone.png) | REAL (development) |
| Order Book City (`site/order_book_city.html`) | ![](docs/visual/order_book_city_desktop.png) | ![](docs/visual/order_book_city_phone.png) | SYNTHETIC |
| Hub (`site/scenes.html`) | ![](docs/visual/scenes_desktop.png) | ![](docs/visual/scenes_phone.png) | — |
| **3D:** Tether (`site/tether_3d.html`) | ![](docs/visual/tether_3d_desktop.png) | — | SYNTHETIC |
| **3D summary:** Luck Machine (`site/luck_machine_3d.html`) | ![](docs/visual/luck_machine_3d_desktop.png) | — | REAL (summary only, not a null distribution) |

Not yet built as 3D: Constellation, Parameter Terrain, Spectrum, Autopsy, Strategy Graveyard, Symbol Atlas, Order Book City. Their 2D views are above.

## Live pages (static, open in any browser)

| Page | What it shows | Label |
|---|---|---|
| `site/index.html` | First scene: a pair that holds and a pair that breaks | SYNTHETIC |
| `site/constellation.html` | Which planted pairs the test finds | SYNTHETIC |
| `site/luck_machine.html` | Distance method against random-timing nulls | REAL (development) |
| `site/luck_machine_3d.html` | Luck Machine 3D summary (six numbers, not a distribution) | REAL (development) |
| `site/parameter_terrain.html` | Engle-Granger settings grid | REAL (development) |
| `site/spectrum.html` | Luck in the settings, reversion speed, sectors | REAL (development) |
| `site/strategy_graveyard.html` | All 15 logged trials | REAL (development) |
| `site/autopsy.html` | One planted pair, day by day | SYNTHETIC |
| `site/symbol_atlas.html` | Stock price history checks | REAL (development) |
| `site/order_book_city.html` | C++ order book in WebAssembly, in the browser | SYNTHETIC |
| `site/tether_3d.html` | Planted pairs as spheres on ropes (3D, with 2D fallback) | SYNTHETIC |
| `site/scenes.html` | Hub linking all pages | — |

Every chart page has zoom buttons, keyboard focus on each mark, and a "Save PNG" button.

## Licence

MIT. See `LICENSE`.

## Project files

| Path | What it holds |
|---|---|
| `src/jodicheck/` | Code: data, strategies, backtest, statistics, app |
| `tests/` | Tests, including checks against hand calculations and known answers (run `python -m pytest`) |
| `results/` | Saved outputs of each run |
| `docs/charts/` | Charts used in this README |
| `docs/ROUND3_REPORT.md` | Audit fixes, the test that proves each, and what is still unchecked |
| `DEFENCE.md` | 100 questions and answers on the method and the results |
| `DECISIONS.md` | Every design decision, numbered |
| `STATUS.md` | What is built, what is tested, and what is not done |
