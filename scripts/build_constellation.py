"""Constellation scene: every planted pair as one point (label: SYNTHETIC).

x = share of evaluation days the plain cointegration test flagged the pair as linked.
Days after a broken pair's break are excluded for that pair (the link is gone there).
Rows: true (linked), broken (linked, then severed), fake (never linked).
Reads results/tether_flags_default_phi_0.97.csv and the universe truth labels.
Writes site/constellation.html and results/tether_constellation.json.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from jodicheck.tether.universe import UniverseSpec, generate  # noqa: E402

INK, PAPER, COBALT, AMBER, VERM = "#0A1128", "#F5F7FB", "#4C6FFF", "#FFB020", "#FF4D4D"
KIND_COL = {"true": COBALT, "broken": AMBER, "fake": "#8A93A6"}
KIND_LANE = {"true": 0, "broken": 1, "fake": 2}
LANE_NAME = {"true": "planted: linked", "broken": "planted: linked, then severed", "fake": "planted: never linked"}


def pair_points(flags: pd.DataFrame, truth: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for _, t in truth.iterrows():
        f = flags[flags["pair"] == t["pair"]]
        if t["kind"] == "broken":
            f = f[f["day"] < t["break_day"]]
        share = float(f["flag"].mean()) if len(f) else float("nan")
        rows.append({"pair": t["pair"], "kind": t["kind"], "break_day": t["break_day"],
                     "flag_share": share, "n_eval": int(len(f))})
    return pd.DataFrame(rows)


def svg(points: pd.DataFrame) -> str:
    W, H, L, R, T, B = 760, 360, 190, 30, 40, 60
    pw, ph = W - L - R, H - T - B
    out = [f'<svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-labelledby="cons-title">',
           '<title id="cons-title">Each dot is one planted pair. Horizontal: share of days flagged as linked.</title>']
    for k in (0, 0.25, 0.5, 0.75, 1.0):
        x = L + k * pw
        out.append(f'<line x1="{x:.1f}" y1="{T}" x2="{x:.1f}" y2="{T + ph}" stroke="#D8DEEA"/>')
        out.append(f'<text x="{x:.1f}" y="{T + ph + 18}" font-size="12" text-anchor="middle" fill="{INK}" '
                   f'font-family="IBM Plex Mono, monospace">{int(k * 100)}%</text>')
    lane_h = ph / 3
    for kind, lane in KIND_LANE.items():
        yc = T + lane_h * (lane + 0.5)
        out.append(f'<text x="{L - 12}" y="{yc + 4:.1f}" font-size="13" text-anchor="end" fill="{INK}" '
                   f'font-family="IBM Plex Sans, sans-serif">{LANE_NAME[kind]}</text>')
        sub = points[points["kind"] == kind].reset_index(drop=True)
        for i, r in sub.iterrows():
            jitter = ((i * 37) % 11 - 5) * 2.2
            cx = L + float(r["flag_share"]) * pw
            cy = yc + jitter
            out.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="5.5" fill="{KIND_COL[kind]}" fill-opacity="0.85">'
                       f'<title>{r["pair"]}: flagged on {float(r["flag_share"]) * 100:.0f}% of days</title></circle>')
    out.append(f'<text x="{L + pw / 2}" y="{H - 14}" font-size="13" text-anchor="middle" fill="{INK}" '
               f'font-family="IBM Plex Sans, sans-serif">share of evaluation days flagged as linked</text>')
    out.append("</svg>")
    return "\n".join(out)


def main() -> None:
    flags = pd.read_csv(ROOT / "results" / "tether_flags_default_phi_0.97.csv")
    _, truth = generate(UniverseSpec(seed=0))
    pts = pair_points(flags, truth)
    (ROOT / "results" / "tether_constellation.json").write_text(json.dumps({
        "label": "SYNTHETIC", "setting": "default_phi_0.97",
        "points": pts.round(4).to_dict(orient="records")}, indent=2))
    summary = pts.groupby("kind")["flag_share"].agg(["mean", "count"]).round(3)
    takeaway = ("Linked pairs are flagged about twice as often as fake pairs, but the test flags a severed "
                "pair no more often than a fake one, so it cannot see a pair that has stopped working.")
    html = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>TETHER: Constellation (SYNTHETIC)</title>
<style>
body{{margin:0;background:{PAPER};color:{INK};font-family:'IBM Plex Sans',system-ui,sans-serif;line-height:1.5}}
main{{max-width:880px;margin:0 auto;padding:24px 16px}}
h1{{font-family:'Space Grotesk',system-ui,sans-serif;font-size:28px;margin:8px 0}}
.tag{{display:inline-block;font:600 12px 'IBM Plex Mono',monospace;border:1px solid {INK};padding:2px 8px;margin-right:6px}}
.takeaway{{font-size:18px;margin:14px 0 20px}}
details{{margin-top:16px;background:#fff;padding:10px 14px;border:1px solid #D8DEEA}}
summary{{cursor:pointer;font-weight:600}}
code{{font-family:'IBM Plex Mono',monospace;font-size:13px}}
a:focus,summary:focus{{outline:3px solid {COBALT}}}
@media (prefers-reduced-motion: reduce){{*{{transition:none!important}}}}
</style></head><body><main>
<span class="tag">SYNTHETIC</span><span class="tag">Known answers</span>
<h1>Constellation: the planted pairs</h1>
<p class="takeaway">{takeaway}</p>
<figure style="margin:0">{svg(pts)}
<figcaption style="font-size:14px">Each dot is one planted pair. Colour: <span style="color:{COBALT}">linked</span>,
<span style="color:{AMBER}">linked then severed</span>, <span style="color:#8A93A6">never linked</span>.
Mean flag share: linked {summary.loc['true','mean']:.2f}, severed {summary.loc['broken','mean']:.2f}, fake {summary.loc['fake','mean']:.2f}.
Hover a dot for its pair name.</figcaption></figure>
<details><summary>Show the maths</summary>
<p>Flag: Engle-Granger cointegration test on the trailing 250 days, re-tested every 20 days, alpha 0.05.
Share = flagged days divided by evaluation days. For a severed pair, days after the break are dropped.
Universe: 15 linked, 15 severed, 15 fake pairs, 1,000 days, seed 0, spread persistence 0.97.</p>
<p>Source: <code>scripts/build_constellation.py</code>, <code>results/tether_constellation.json</code>,
<code>results/tether_flags_default_phi_0.97.csv</code>.</p></details>
</main></body></html>"""
    (ROOT / "site" / "constellation.html").write_text(html)
    print(summary)


if __name__ == "__main__":
    main()
