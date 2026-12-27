"""Parameter Terrain scene (label: REAL, development period only).

Engle-Granger development Sharpe over the entry x stop grid (3 x 3), from results/trials.jsonl.
The default setting (entry 2.0, stop 4.0) is outlined. Writes site/parameter_terrain.html and
results/parameter_terrain.json. The takeaway is computed from the grid.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INK, PAPER, COBALT, VERM = "#0A1128", "#F5F7FB", "#4C6FFF", "#FF4D4D"
DEFAULT = (2.0, 4.0)


def grid_cells() -> dict[tuple[float, float], float]:
    cells = {}
    for line in (ROOT / "results" / "trials.jsonl").read_text().splitlines():
        r = json.loads(line)
        if r["stage"].startswith("grid") and r["method"] == "engle_granger":
            cells[(float(r["entry"]), float(r["stop"]))] = float(r["sharpe"])
    return cells


def colour(v: float, lo: float, hi: float) -> str:
    # diverging: vermilion for negative, cobalt for positive, paper at zero
    if v >= 0:
        t = v / hi if hi > 0 else 0.0
        base, tgt = (245, 247, 251), (76, 111, 255)
    else:
        t = v / lo if lo < 0 else 0.0
        base, tgt = (245, 247, 251), (255, 77, 77)
    t = max(0.0, min(1.0, t))
    rgb = [round(b + (g - b) * t) for b, g in zip(base, tgt, strict=True)]
    return "#{:02X}{:02X}{:02X}".format(*rgb)


def main() -> None:
    cells = grid_cells()
    entries = sorted({k[0] for k in cells})
    stops = sorted({k[1] for k in cells})
    vals = list(cells.values())
    lo, hi = min(vals), max(vals)
    signs = sum(v > 0 for v in vals)
    takeaway = (f"Engle-Granger's development Sharpe runs from {lo:+.2f} to {hi:+.2f} across {len(vals)} entry and "
                f"stop settings, and only {signs} of them are positive. The sign depends on the thresholds.")
    data = {"label": "REAL", "scope": "development period only (not out-of-sample)",
            "entries": entries, "stops": stops,
            "cells": [{"entry": e, "stop": s, "sharpe": cells[(e, s)]} for e in entries for s in stops],
            "min": lo, "max": hi, "positive_cells": signs, "takeaway": takeaway}
    (ROOT / "results" / "parameter_terrain.json").write_text(json.dumps(data, indent=2))

    cw, ch, L, T = 130, 70, 110, 60
    W = L + cw * len(stops) + 30
    H = T + ch * len(entries) + 60
    parts = [f'<svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-labelledby="pt-title">',
             '<title id="pt-title">Engle-Granger development Sharpe by entry and stop threshold</title>']
    for j, s in enumerate(stops):
        parts.append(f'<text x="{L + j * cw + cw / 2}" y="{T - 14}" font-size="13" text-anchor="middle" fill="{INK}" '
                     f'font-family="IBM Plex Sans, sans-serif">stop {s:g}</text>')
    for i, e in enumerate(entries):
        parts.append(f'<text x="{L - 12}" y="{T + i * ch + ch / 2 + 5}" font-size="13" text-anchor="end" fill="{INK}" '
                     f'font-family="IBM Plex Sans, sans-serif">entry {e:g}</text>')
        for j, s in enumerate(stops):
            v = cells[(e, s)]
            x, y = L + j * cw, T + i * ch
            parts.append(f'<rect x="{x + 2}" y="{y + 2}" width="{cw - 4}" height="{ch - 4}" fill="{colour(v, lo, hi)}"/>')
            if (e, s) == DEFAULT:
                parts.append(f'<rect x="{x + 1}" y="{y + 1}" width="{cw - 2}" height="{ch - 2}" fill="none" '
                             f'stroke="{INK}" stroke-width="2.5"/>')
            parts.append(f'<text x="{x + cw / 2}" y="{y + ch / 2 + 5}" font-size="15" text-anchor="middle" fill="{INK}" '
                         f'font-family="IBM Plex Mono, monospace">{v:+.2f}</text>')
    parts.append(f'<text x="0" y="{H - 12}" font-size="12" fill="{INK}" font-family="IBM Plex Sans, sans-serif">'
                 f'Outlined: default (entry 2, stop 4). Blue = positive, red = negative.</text>')
    parts.append("</svg>")
    html = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>TETHER: Parameter Terrain (REAL, development period)</title>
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
<h1>Parameter Terrain: how the answer moves with the thresholds</h1>
<p class="takeaway">{takeaway}</p>
<figure style="margin:0">{''.join(parts)}
<figcaption style="font-size:14px">Each cell is one entry and stop setting for the Engle-Granger method, after costs, on development data.</figcaption></figure>
<details><summary>Show the maths</summary>
<p>Grid: entry thresholds 1.5, 2.0, 2.5; stop thresholds 3, 4, 5 (z-score units). Each cell is one full development run.
This is a 3 by 3 grid, not a full sweep. It shows sensitivity, and it is not a search for the best cell.</p>
<p>Source: <code>scripts/build_parameter_terrain.py</code>, <code>results/trials.jsonl</code>, <code>results/parameter_terrain.json</code>.</p></details>
</main></body></html>"""
    (ROOT / "site" / "parameter_terrain.html").write_text(html)
    print(takeaway)


if __name__ == "__main__":
    main()
