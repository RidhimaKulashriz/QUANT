"""Luck Machine scene (label: REAL, development period only; not out-of-sample).

For each method: the gross P&L of 5,000 random-timing nulls (same trades, random dates)
as a histogram, with the method's real development result marked as a vertical line.
p = (number of nulls at or above the observed result + 1) / (n + 1).
Reads results/timing_null.csv and results/study.json. Writes site/luck_machine.html.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
INK, PAPER, COBALT, GREY = "#0A1128", "#F5F7FB", "#4C6FFF", "#8A93A6"
NAMES = {"distance": "Distance (baseline)", "engle_granger": "Engle-Granger", "kalman": "Kalman hedge",
         "ou_bertram": "OU bands", "copula": "Copula (on returns)", "pca": "PCA"}
ORDER = ["distance", "engle_granger", "kalman", "ou_bertram", "copula", "pca"]
BINS = 40


def p_value(null: np.ndarray, observed: float) -> float:
    return float((np.sum(null >= observed) + 1) / (len(null) + 1))


def panel(method: str, null: np.ndarray, observed: float, p: float, x0: float, y0: float,
          w: float, h: float) -> str:
    lo = min(null.min(), observed) - 0.02
    hi = max(null.max(), observed) + 0.02
    counts, edges = np.histogram(null, bins=BINS, range=(lo, hi))
    top = counts.max() if counts.max() else 1
    out = [f'<g transform="translate({x0:.1f},{y0:.1f})">',
           f'<text x="0" y="14" font-size="14" font-weight="600" fill="{INK}" '
           f'font-family="IBM Plex Sans, sans-serif">{NAMES[method]}</text>']
    pl, pr, pt, pb = 0, 0, 46, 30
    pw, ph = w - pl - pr, h - pt - pb
    bw = pw / BINS
    for i, c in enumerate(counts):
        bh = ph * c / top
        out.append(f'<rect x="{pl + i * bw:.2f}" y="{pt + ph - bh:.2f}" width="{bw - 0.8:.2f}" '
                   f'height="{bh:.2f}" fill="{GREY}" fill-opacity="0.7"/>')
    xo = pl + (observed - lo) / (hi - lo) * pw
    out.append(f'<line x1="{xo:.2f}" y1="{pt - 4}" x2="{xo:.2f}" y2="{pt + ph}" stroke="{COBALT}" stroke-width="2.5"/>')
    out.append(f'<text x="{pl}" y="{pt - 12}" font-size="12" fill="{INK}" '
               f'font-family="IBM Plex Mono, monospace">real {observed:+.2f}, p = {p:.3f}</text>')
    out.append(f'<line x1="{pl}" y1="{pt + ph}" x2="{pl + pw}" y2="{pt + ph}" stroke="{INK}" stroke-width="0.8"/>')
    out.append("</g>")
    return "\n".join(out)


def main() -> None:
    nulls = pd.read_csv(ROOT / "results" / "timing_null.csv")
    study = json.loads((ROOT / "results" / "study.json").read_text())
    rows, panels = [], []
    W_PANEL, H_PANEL = 380, 190
    for i, m in enumerate(ORDER):
        g = nulls.loc[nulls["method"] == m, "null_gross_pnl"].to_numpy()
        rt = study["luck"][m]["random_timing"]
        obs = float(rt["observed_gross_pnl"])
        p = p_value(g, obs)
        rows.append({"method": m, "observed": obs, "null_mean": float(g.mean()), "p": p, "n": int(len(g))})
        x0 = (i % 2) * (W_PANEL + 20)
        y0 = (i // 2) * (H_PANEL + 10)
        panels.append(panel(m, g, obs, p, x0, y0, W_PANEL, H_PANEL))
    (ROOT / "results" / "luck_machine.json").write_text(json.dumps(
        {"label": "REAL", "scope": "development period only (not out-of-sample)", "rows": rows}, indent=2))
    W = 2 * W_PANEL + 20
    H = 3 * (H_PANEL + 10)
    svg = (f'<svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-labelledby="lm-title">'
           f'<title id="lm-title">Random-timing nulls per method, with the real result marked</title>'
           + "\n".join(panels) + "</svg>")
    takeaway = ("Only the distance method's real result is unlikely under random timing (p = 0.03). "
                "After correcting for 15 settings tried, its deflated Sharpe is 0.37, below the usual bar. "
                "Not confirmed.")
    html = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>TETHER: Luck Machine (REAL, development period)</title>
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
@media (max-width: 720px){{svg text{{font-size:11px}}}}
@media (prefers-reduced-motion: reduce){{*{{transition:none!important}}}}
</style></head><body><main>
<span class="tag">REAL</span><span class="tag">Development period only</span>
<h1>Luck Machine: could random timing do as well?</h1>
<p class="takeaway">{takeaway}</p>
<figure style="margin:0">{svg}
<figcaption style="font-size:14px">Grey: P&amp;L from 5,000 random-timing runs (same trades, random dates).
Blue line: the method's real development result, before costs.
p is the share of random runs at or above the real result, with the +1 correction.</figcaption></figure>
<details><summary>Show the maths</summary>
<p>Null: each run keeps the method's trades and shifts their dates at random. p = (count of null runs at or above the real result + 1) / (5,000 + 1).
The p-values here are not corrected for the 15 settings tried; the deflated Sharpe in the README is.</p>
<p>Source: <code>scripts/build_luck_machine.py</code>, <code>results/timing_null.csv</code>, <code>results/study.json</code>.</p></details>
</main></body></html>"""
    (ROOT / "site" / "luck_machine.html").write_text(html)
    for r in rows:
        print(r["method"], round(r["observed"], 3), round(r["null_mean"], 3), round(r["p"], 4))


if __name__ == "__main__":
    main()
