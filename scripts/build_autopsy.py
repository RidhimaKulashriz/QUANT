"""Autopsy scene (label: SYNTHETIC). One planted broken pair, traced day by day.

Pair choice (rule, in code): the broken pair with the most flagged evaluation days BEFORE its break
(ties by name). Top: planted spread log(B) - log(A), break day marked. Bottom: the plain
Engle-Granger p-value at each evaluation day, with alpha 0.05; filled dots = flagged as linked.
Writes site/autopsy.html and results/autopsy.json.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from jodicheck.tether.universe import UniverseSpec, generate  # noqa: E402

INK, PAPER, COBALT, AMBER, VERM, GREY = "#0A1128", "#F5F7FB", "#4C6FFF", "#FFB020", "#FF4D4D", "#8A93A6"


def choose_pair(flags: pd.DataFrame, truth: pd.DataFrame) -> str:
    b = truth[truth["kind"] == "broken"]
    counts = {}
    for _, t in b.iterrows():
        f = flags[(flags["pair"] == t["pair"]) & (flags["day"] < t["break_day"])]
        counts[t["pair"]] = int(f["flag"].sum())
    return sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]


def line_path(xs, ys, color, width=1.8) -> str:
    pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in zip(xs, ys, strict=True))
    return f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="{width}"/>'


def main() -> None:
    flags = pd.read_csv(ROOT / "results" / "tether_flags_default_phi_0.97.csv")
    prices, truth = generate(UniverseSpec(seed=0))
    pair = choose_pair(flags, truth)
    t = truth[truth["pair"] == pair].iloc[0]
    bd = int(t["break_day"])
    spread = np.log(prices[f"{pair}_B"].values) - np.log(prices[f"{pair}_A"].values)
    f = flags[flags["pair"] == pair].reset_index(drop=True)
    pre = f[f["day"] < bd]
    post = f[f["day"] >= bd]
    takeaway = (f"The planted link breaks on day {bd}. The plain test flagged {pair} on {int(pre['flag'].sum())} of "
                f"{len(pre)} days before the break and on {int(post['flag'].sum())} of {len(post)} days after it. "
                "The break is clear in the spread, but the test's flags do not follow it.")
    data = {"label": "SYNTHETIC", "pair": pair, "break_day": bd,
            "flagged_before": int(pre["flag"].sum()), "n_before": int(len(pre)),
            "flagged_after": int(post["flag"].sum()), "n_after": int(len(post)),
            "takeaway": takeaway}
    (ROOT / "results" / "autopsy.json").write_text(json.dumps(data, indent=2))

    W, H = 760, 520
    L, R = 60, 20
    pw = W - L - R
    # top panel
    top0, toph = 30, 200
    s_lo, s_hi = float(spread.min()), float(spread.max())
    pad = 0.05 * (s_hi - s_lo)
    xs = L + np.arange(len(spread)) / (len(spread) - 1) * pw
    ys = top0 + toph - (spread - (s_lo - pad)) / ((s_hi + pad) - (s_lo - pad)) * toph
    bx = L + bd / (len(spread) - 1) * pw
    # bottom panel
    bot0, both = 300, 170
    pmax = 1.0
    fx = L + f["day"].to_numpy() / (len(spread) - 1) * pw
    fy = bot0 + both - f["p"].to_numpy() / pmax * both
    a_y = bot0 + both - 0.05 / pmax * both
    parts = [f'<svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-labelledby="au-title">',
             f'<title id="au-title">Planted spread of {pair} with its break day, and the plain test p-value over time</title>',
             f'<text x="{L}" y="{top0 - 10}" font-size="13" fill="{INK}" font-family="IBM Plex Sans, sans-serif">'
             f'planted spread, log(B) - log(A)</text>',
             line_path(xs, ys, COBALT),
             f'<line x1="{bx:.1f}" y1="{top0}" x2="{bx:.1f}" y2="{top0 + toph}" stroke="{VERM}" stroke-width="2"/>',
             f'<text x="{bx + 6:.1f}" y="{top0 + 14}" font-size="12" fill="{VERM}" font-family="IBM Plex Mono, monospace">'
             f'break, day {bd}</text>',
             f'<text x="{L}" y="{bot0 - 14}" font-size="13" fill="{INK}" font-family="IBM Plex Sans, sans-serif">'
             f'plain test p-value (filled = flagged as linked)</text>',
             f'<line x1="{L}" y1="{a_y:.1f}" x2="{L + pw}" y2="{a_y:.1f}" stroke="{GREY}" stroke-dasharray="4 4"/>',
             f'<text x="{L}" y="{a_y - 6:.1f}" font-size="11" text-anchor="start" fill="{INK}" '
             f'font-family="IBM Plex Mono, monospace">alpha 0.05</text>',
             f'<line x1="{bx:.1f}" y1="{bot0}" x2="{bx:.1f}" y2="{bot0 + both}" stroke="{VERM}" stroke-width="2"/>']
    for x, y, fl in zip(fx, fy, f["flag"], strict=True):
        parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="{COBALT if fl else "none"}" stroke="{COBALT}"/>')
    parts.append(f'<text x="{L}" y="{H - 8}" font-size="12" fill="{INK}" font-family="IBM Plex Mono, monospace">'
                 f'day 0 to day {len(spread) - 1}</text>')
    parts.append("</svg>")
    svg = "\n".join(parts)
    html = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>TETHER: Autopsy (SYNTHETIC)</title>
<style>
body{{margin:0;background:{PAPER};color:{INK};font-family:'IBM Plex Sans',system-ui,sans-serif;line-height:1.5}}
main{{max-width:880px;margin:0 auto;padding:24px 16px}}
h1{{font-family:'Space Grotesk',system-ui,sans-serif;font-size:28px;margin:8px 0}}
.tag{{display:inline-block;font:600 12px 'IBM Plex Mono',monospace;border:1px solid {INK};padding:2px 8px;margin-right:6px}}
.takeaway{{font-size:18px;margin:14px 0 20px}}
details{{margin-top:16px;background:#fff;padding:10px 14px;border:1px solid #D8DEEA}}
summary{{cursor:pointer;font-weight:600}}
code{{font-family:'IBM Plex Mono',monospace;font-size:13px}}
svg{{max-width:100%;height:auto}}
@media (max-width: 720px){{svg text{{font-size:10px}}}}
@media (prefers-reduced-motion: reduce){{*{{transition:none!important}}}}
</style></head><body><main>
<span class="tag">SYNTHETIC</span><span class="tag">Known answers</span>
<h1>Autopsy: {pair}</h1>
<p class="takeaway">{takeaway}</p>
<figure style="margin:0">{svg}
<figcaption style="font-size:14px">Top: the planted spread, which is stationary before the break and a random walk after it.
Bottom: the plain test's p-value on each evaluation day, using only data up to that day.</figcaption></figure>
<details><summary>Show the maths</summary>
<p>Pair chosen by rule: the broken pair with the most flagged evaluation days before its break (ties by name). Universe: seed 0, 1,000 days, break day {bd}, spread persistence 0.97.
Test: Engle-Granger on the trailing 250 days, re-tested every 20 days, alpha 0.05. Only data up to each evaluation day is used.</p>
<p>Source: <code>scripts/build_autopsy.py</code>, <code>results/autopsy.json</code>, <code>results/tether_flags_default_phi_0.97.csv</code>.</p></details>
</main></body></html>"""
    (ROOT / "site" / "autopsy.html").write_text(html)
    print(takeaway)


if __name__ == "__main__":
    main()
