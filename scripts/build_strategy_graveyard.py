"""Strategy Graveyard scene (label: REAL, development period only).

Every trial logged by the study run (results/trials.jsonl): the six default methods plus the
Engle-Granger entry/stop grid. Each trial is one row, sorted by development Sharpe.
Positive Sharpe = alive on development data; otherwise = buried. The takeaway is computed from the log.
Writes site/strategy_graveyard.html and results/strategy_graveyard.json.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INK, PAPER, COBALT, GREY, VERM = "#0A1128", "#F5F7FB", "#4C6FFF", "#8A93A6", "#FF4D4D"
NAMES = {"distance": "Distance", "engle_granger": "Engle-Granger", "kalman": "Kalman hedge",
         "ou_bertram": "OU bands", "copula": "Copula (on returns)", "pca": "PCA"}


def load_trials() -> list[dict]:
    rows = [json.loads(line) for line in (ROOT / "results" / "trials.jsonl").read_text().splitlines() if line.strip()]
    for r in rows:
        r["label"] = (f"{NAMES.get(r['method'], r['method'])}, entry {r['entry']:g}, stop {r['stop']:g}"
                      if r["stage"].startswith("grid") else NAMES.get(r["method"], r["method"]))
        r["alive"] = r["sharpe"] > 0
    return sorted(rows, key=lambda r: r["sharpe"], reverse=True)


def svg(rows: list[dict]) -> str:
    W, H, L, R, T = 760, 40 + 24 * len(rows), 330, 60, 20
    lo = min(0.0, min(r["sharpe"] for r in rows)) - 0.3
    hi = max(0.0, max(r["sharpe"] for r in rows)) + 0.2
    pw = W - L - R
    x = lambda v: L + (v - lo) / (hi - lo) * pw  # noqa: E731
    out = [f'<svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-labelledby="sg-title">',
           '<title id="sg-title">Development Sharpe of every logged trial, sorted</title>']
    out.append(f'<line x1="{x(0):.1f}" y1="{T}" x2="{x(0):.1f}" y2="{H - 8}" stroke="{INK}" stroke-width="1"/>')
    for i, r in enumerate(rows):
        y = T + 12 + i * 24
        col = COBALT if r["alive"] else GREY
        out.append(f'<text x="{L - 10}" y="{y + 4}" font-size="12" text-anchor="end" fill="{INK}" '
                   f'font-family="IBM Plex Sans, sans-serif">{r["label"]}</text>')
        out.append(f'<line x1="{x(0):.1f}" y1="{y}" x2="{x(r["sharpe"]):.1f}" y2="{y}" stroke="{col}" stroke-width="2"/>')
        out.append(f'<circle cx="{x(r["sharpe"]):.1f}" cy="{y}" r="5" fill="{col}">'
                   f'<title>{r["label"]}: Sharpe {r["sharpe"]:+.2f}</title></circle>')
        tx = x(r["sharpe"]) + 8 if r["sharpe"] >= 0 else x(r["sharpe"]) - 8
        anchor = "start" if r["sharpe"] >= 0 else "end"
        out.append(f'<text x="{tx:.1f}" y="{y + 4}" font-size="11" text-anchor="{anchor}" fill="{INK}" '
                   f'font-family="IBM Plex Mono, monospace">{r["sharpe"]:+.2f}</text>')
    out.append("</svg>")
    return "\n".join(out)


def main() -> None:
    rows = load_trials()
    grid = [r for r in rows if r["stage"].startswith("grid")]
    alive = [r for r in rows if r["alive"]]
    eg = [r["sharpe"] for r in grid]
    takeaway = (f"{len(rows) - len(alive)} of {len(rows)} trials did not have a positive development Sharpe. "
                f"Changing only the Engle-Granger entry and stop thresholds moves its Sharpe from "
                f"{min(eg):+.2f} to {max(eg):+.2f}, so one good setting says little about the method.")
    summary = {"label": "REAL", "scope": "development period only (not out-of-sample)",
               "n_trials": len(rows), "n_alive": len(alive), "n_buried": len(rows) - len(alive),
               "eg_grid_min": min(eg), "eg_grid_max": max(eg), "rows": rows}
    (ROOT / "results" / "strategy_graveyard.json").write_text(json.dumps(summary, indent=2))
    html = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>TETHER: Strategy Graveyard (REAL, development period)</title>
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
<span class="tag">REAL</span><span class="tag">Development period only</span>
<h1>Strategy Graveyard: every trial we ran</h1>
<p class="takeaway">{takeaway}</p>
<figure style="margin:0">{svg(rows)}
<figcaption style="font-size:14px">Each row is one logged trial, sorted by development Sharpe (annualised, after costs).
Blue: positive Sharpe on development data (still alive). Grey: buried. Nothing here is out-of-sample.</figcaption></figure>
<details><summary>Show the maths</summary>
<p>The log holds the 6 default methods and the Engle-Granger grid (entry 1.5 to 2.5, stop 3 to 5). Trial count is 15, which is the input to the deflated Sharpe ratio in the README.
Known issue: the Engle-Granger default (entry 2, stop 4) is logged twice, once as the default run and once in the grid. That gives 14 distinct settings. The deflated Sharpe still uses 15 until this is decided.</p>
<p>Unused in the count:
Sharpe here is not corrected for the number of trials; the deflated Sharpe is.</p>
<p>Source: <code>scripts/build_strategy_graveyard.py</code>, <code>results/trials.jsonl</code>, <code>results/strategy_graveyard.json</code>.</p></details>
</main></body></html>"""
    (ROOT / "site" / "strategy_graveyard.html").write_text(html)
    print(takeaway)


if __name__ == "__main__":
    main()
