"""Build the JodiCheck paper (PDF). Numbers are read from results/*.json; figures are the saved charts.

Output: docs/paper/JodiCheck_paper.pdf. Plain ASCII text so the default PDF font renders every character.
"""
from __future__ import annotations

import json
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    Image,
    Paragraph,
    Preformatted,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
OUT = ROOT / "docs" / "paper" / "JodiCheck_paper.pdf"


def load():
    study = json.loads((RES / "study.json").read_text())
    health = json.loads((RES / "health_test.json").read_text())
    bfs = json.loads((RES / "tether_bfs.json").read_text())
    fast = json.loads((RES / "engine_latency_fast.json").read_text())
    base = json.loads((RES / "engine_latency.json").read_text())
    spec = json.loads((RES / "spectral_view.json").read_text())
    return study, health, bfs, fast, base, spec


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def build() -> None:
    study, health, bfs, fast, base, spec = load()
    dev = study["dev_summary"]
    luck = study["luck"]["distance"]
    cs = study["cost_sweep"]["distance"]
    ss = getSampleStyleSheet()
    body = ParagraphStyle("body", parent=ss["BodyText"], alignment=TA_JUSTIFY, fontSize=10, leading=13.5, spaceAfter=6)
    h1 = ParagraphStyle("h1", parent=ss["Heading1"], fontSize=15, spaceBefore=10, spaceAfter=6)
    h2 = ParagraphStyle("h2", parent=ss["Heading2"], fontSize=12, spaceBefore=8, spaceAfter=4)
    title = ParagraphStyle("title", parent=ss["Title"], fontSize=18, leading=22)
    cap = ParagraphStyle("cap", parent=body, fontSize=8.5, leading=11, textColor=colors.HexColor("#4A5573"))
    code = ParagraphStyle("code", parent=ss["Code"], fontSize=8, leading=10)

    story = []
    story.append(Paragraph("Do pairs that move together keep moving together?", title))
    story.append(Paragraph("A development-period audit of distance, cointegration, copula and PCA pair trading on Indian large caps", ParagraphStyle("sub", parent=body, alignment=1, fontSize=11)))
    story.append(Paragraph("Status: development period only. The old holdout is void and no out-of-sample claim is made. Not trading advice.", cap))
    story.append(Spacer(1, 8))

    story.append(Paragraph("Abstract", h2))
    story.append(Paragraph(
        "We test whether pairs of Indian listed stocks that have moved together keep moving together, and whether a "
        "simple pair-trading rule survives trading costs and a series of luck checks. On the development period, the "
        f"distance method reaches a Sharpe ratio of {dev['distance']['sharpe']:.2f} and a total return of "
        f"{study['cost_sweep']['distance']['1.0']*100:.1f}% at default costs. Its deflated Sharpe ratio is "
        f"{luck['deflated_sharpe']['dsr_probability']:.2f}, below the usual 0.95 bar, and its bootstrap interval for the "
        f"annualised Sharpe runs from {luck['bootstrap']['ci_low_ann']:.2f} to {luck['bootstrap']['ci_high_ann']:.2f}. "
        f"It beats random timing at the 5 percent level (p = {luck['random_timing']['p_value']:.3f}). The other methods do not. "
        "A Healthy/Weakening/Broken label does not predict survival, and a break-probability score does not beat its base rate "
        "on synthetic data. We report these as negative results and list the limits in full.", body))

    story.append(Paragraph("1. Question and data", h1))
    story.append(Paragraph(
        "The study universe is 50 NSE stocks in 8 sectors (config.yaml), with prices from Yahoo Finance as adjusted closes. "
        "VEDL is excluded permanently, and TMPV is excluded for a 40 percent price break on 2025-10-14; neither price history is adjusted. "
        "The development period has 17 walk-forward windows (504 training days, 126 test days). The last 252 trading days were set aside as a holdout. "
        "That holdout was run once, is now void, and is not cited. Survivorship bias is stated as a limit: the stock list is made of names that are large today.", body))
    story.append(Paragraph(
        "A systematic check of daily moves of 25 percent or more across the 50 stocks found 8, and each matches a news report "
        "(PSU bank rally on 2017-10-25, COVID-crash moves in March 2020, and an IndusInd derivatives disclosure on 2025-03-11). "
        "Smaller moves and price levels are not yet checked.", body))

    story.append(Paragraph("2. Methods", h1))
    story.append(Paragraph(
        "Each strategy returns a spread and a hedge. Selection runs inside each training window only: pairs are formed within sectors, "
        "tested for cointegration (Engle-Granger), filtered by unit-root and stationarity checks, and corrected across all candidate pairs with "
        "Benjamini-Hochberg before the hard filters are applied. The distance and copula hedges are the last training close ratio, so each leg has equal dollars at entry. "
        "The trade rule enters at |z| of 2, exits at zero, stops at |z| of 4, and times out at three half-lives. A signal at the close trades the next day. "
        "Costs are a securities transaction tax on futures sells, stamp duty on buys, 0.05 percent slippage per side, and 18 percent GST on brokerage and exchange fees.", body))
    story.append(Paragraph(
        "The luck checks are: a random-timing test (the same trades moved to 5,000 random dates), a bootstrap of the Sharpe ratio, a deflated Sharpe ratio "
        "over the 15 logged trials, a probability of backtest overfitting (PBO, combinatorially symmetric cross-validation), and a simplified SPA test. "
        "A health label and a break-warning score are also tested against their base rates.", body))

    story.append(Paragraph("3. Results on the development period (REAL)", h1))
    rows = [["Method", "Sharpe", "Total return (1x cost)", "Trades"]]
    names = {"distance": "Distance", "ou_bertram": "OU bands", "engle_granger": "Engle-Granger", "kalman": "Kalman", "copula": "Copula", "pca": "PCA"}
    for k, label in names.items():
        d = dev[k]
        rows.append([label, f"{d['sharpe']:+.3f}", f"{d['total_return']*100:+.1f}%", str(d["n_trades"])])
    t = Table(rows, colWidths=[4.2 * cm, 2.6 * cm, 4.6 * cm, 2.2 * cm])
    t.setStyle(TableStyle([
        ("FONTSIZE", (0, 0), (-1, -1), 9), ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E3E8F3")),
        ("BACKGROUND", (0, 1), (-1, 1), colors.HexColor("#DDE5FF")), ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#9AA3B8")),
    ]))
    story.append(t)
    story.append(Paragraph("Table 1. Development-period results after the hedge and copula fixes (results/study.json). Source: REAL.", cap))
    story.append(Spacer(1, 6))
    story.append(Paragraph(
        f"Costs matter. The distance method's total return falls from {cs['0.0']*100:.1f}% before costs to {cs['1.0']*100:.1f}% at 1x, "
        f"{cs['2.0']*100:.1f}% at 2x and {cs['3.0']*100:.1f}% at 3x. Figure 1 shows the sweep for every method.", body))
    story.append(Image(str(ROOT / "docs/charts/01_cost_sweep.png"), width=15 * cm, height=8.5 * cm))
    story.append(Paragraph("Figure 1. Total return against cost multiple (docs/charts/01_cost_sweep.png). Source: REAL.", cap))

    story.append(Paragraph("4. Luck checks", h1))
    story.append(Paragraph(
        f"Random timing gives p = {luck['random_timing']['p_value']:.3f} for the distance method, with the null mean at {luck['random_timing']['null_mean']:.3f} "
        f"and the real result at {luck['random_timing']['observed_gross_pnl']:.3f}. The other methods have p-values from 0.27 to 0.94. "
        f"The deflated Sharpe ratio is {luck['deflated_sharpe']['dsr_probability']:.2f}. The PBO is {study['pbo']['pbo']:.2f} over "
        f"{study['pbo']['n_combinations']} combinations. These checks are on the development period only, and none of them corrects for the choice of method.", body))
    story.append(Image(str(ROOT / "docs/charts/03_random_timing_null.png"), width=15 * cm, height=8.5 * cm))
    story.append(Paragraph("Figure 2. Random-timing null for each method (docs/charts/03_random_timing_null.png). Source: REAL.", cap))

    story.append(Paragraph("5. Negative results", h1))
    hl = health["stay_rate_by_label"]
    story.append(Paragraph(
        f"Health labels. Pairs labelled Healthy stayed linked {hl['Healthy']['rate']*100:.1f}% of the time after 126 trading days; Broken pairs "
        f"{hl['Broken']['rate']*100:.1f}%. The difference is {health['healthy_minus_broken']['difference']*100:+.1f} points, p = {health['healthy_minus_broken']['p_value_two_sided']:.2f}. "
        f"The label is not validated. Warned pairs broke at a rate of {health['warning']['lift_vs_base_rate']['precision']*100:.1f}%, against a base rate of "
        f"{health['warning']['lift_vs_base_rate']['base_rate']*100:.1f}%, so the warning adds no information (lift {health['warning']['lift_vs_base_rate']['lift']:.3f}). "
        "Figure 3 shows the health result.", body))
    story.append(Image(str(ROOT / "docs/charts/04_health_negative_result.png"), width=15 * cm, height=8.5 * cm))
    story.append(Paragraph("Figure 3. Health labels and the warning check (docs/charts/04_health_negative_result.png). Source: REAL.", cap))
    story.append(Paragraph(
        f"Break score (SYNTHETIC). On a simulated market with planted breaks, the break-probability score has a Brier score of {bfs['settings']['faster_phi_0.90']['models']['bfs']['brier']:.4f} "
        f"against a base rate of {bfs['settings']['faster_phi_0.90']['models']['base_rate']['brier']:.4f} and a p-value model of "
        f"{bfs['settings']['faster_phi_0.90']['models']['pvalue']['brier']:.4f}. The score does not clearly beat the base rate. "
        "The planted labels exist only in simulation; on real data no break label can be validated yet.", body))

    story.append(Paragraph("6. Spectrum of spreads", h1))
    acc, ctl, dif = spec["accepted"], spec["control"], spec["slow_band_difference_accepted_minus_control"]
    story.append(Paragraph(
        f"We computed the power spectrum of each accepted pair's spread over its 126-day test span, and compared it with random partners in the same window. "
        f"Accepted pairs put {acc['40-126d']*100:.1f}% of spread power in periods of 40 to 126 days; the control puts {ctl['40-126d']*100:.1f}%. "
        f"The difference is {dif['estimate']*100:+.1f} points, 95% bootstrap interval {dif['ci95_bootstrap'][0]*100:+.1f} to {dif['ci95_bootstrap'][1]*100:+.1f}. "
        "The spread here is an OLS log-spread, not the distance method's exact spread, and the 126-day window resolves the slowest band coarsely. "
        "The result is negative: accepted pairs do not show more slow-moving structure than chance pairing.", body))

    story.append(Paragraph("7. Engine (SYNTHETIC workload)", h1))
    lb = base["latency_ns_median_of_runs"]
    lf = fast["latency_ns_median_of_runs"]
    story.append(Paragraph(
        "We wrote two C++20 limit order books with the same rules (price-time priority, fills at the resting price, duplicate resting ids rejected). "
        "The baseline uses std::map and std::deque. The hot-path FastBook uses a fixed 256-tick window, a preallocated order pool, an open-addressing index, and an intrusive FIFO per level. "
        "Both were run on the same 1,000,000-operation workload (10 percent cancel, 70 percent resting orders, 20 percent aggressive). "
        f"They produce the same {base['fills']:,} fills and the same {base['resting_orders_end']:,} resting orders at the end. "
        f"Median throughput over five runs is {base['ops_per_second_median']:,} operations per second for the baseline and {fast['ops_per_second_median']:,} for FastBook. "
        f"Median p50 latency is {lb['p50']:.0f} ns against {lf['p50']:.0f} ns, and median p99 is {lb['p99']/1000:.1f} us against {lf['p99']:.0f} ns. "
        f"The timed loop of FastBook makes {sum(fast['allocations_in_timed_loop_all_runs'])} heap allocations, counted with a replaced operator new. "
        "These are measurements of synthetic orders on one machine (Intel Xeon 2.60 GHz, g++ 14.2, -O2). They are not market latency, and the timer overhead was not measured separately.", body))
    story.append(Preformatted(
        "tests: 161 Python tests (collected) and the engine test suite; differential test 20 x 2000 random steps vs baseline,\n"
        "mutation check (fills at taker price) caught by the differential test; ASan/UBSan clean.",
        code))

    story.append(Paragraph("8. Limits", h1))
    for line in [
        "Survivorship bias: the universe is large names today, which flatters every result.",
        "One data source (Yahoo Finance adjusted closes). Only the largest daily moves were checked against news.",
        "Small sample: 17 windows on the development period; 23 accepted pair-windows for the spectral and sector views.",
        "Costs are estimates, not a broker's rates. Nothing has traded real money.",
        "The holdout is void. No out-of-sample performance is claimed. The next step is shadow trading under a protocol fixed in advance.",
        "The break score and the alarm are evaluated on simulated data only.",
    ]:
        story.append(Paragraph("- " + line, body))

    story.append(Paragraph("9. Reproducibility", h1))
    story.append(Paragraph(
        "The study, charts, site pages and this paper are rebuilt from saved results by the scripts in scripts/. "
        "Tests run on a clean clone with no local price data (CI runs them that way). The engine runs with engine/run_tests.sh and engine/bench/run_bench.sh. "
        "DEFENCE.md answers 100 questions about the method and results.", body))

    doc = SimpleDocTemplate(str(OUT), pagesize=A4, leftMargin=2.2 * cm, rightMargin=2.2 * cm, topMargin=2 * cm, bottomMargin=2 * cm,
                            title="Do pairs that move together keep moving together?", author="QUANT AGENT")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc.build(story)
    print("wrote", OUT.relative_to(ROOT))


if __name__ == "__main__":
    build()
