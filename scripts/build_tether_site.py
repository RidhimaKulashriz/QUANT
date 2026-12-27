"""Build the first TETHER scene as a static page: site/index.html.

Everything shown is SYNTHETIC and comes from the same generator and saved results as the README.
No external fonts, scripts or images are loaded. The page is plain HTML with inline SVG.
"""
from __future__ import annotations

import html
import json
from pathlib import Path

import pandas as pd

from jodicheck.tether.universe import UniverseSpec, generate

ROOT = Path(__file__).resolve().parents[1]
INK, PAPER, COBALT, AMBER, VERMILION = "#0A1128", "#F5F7FB", "#4C6FFF", "#FFB020", "#FF4D4D"
W, H, PAD = 900, 260, 46


def pair_svg(prices, truth_row, title: str, note: str) -> str:
    a = prices[f"{truth_row.pair}_A"].values
    b = prices[f"{truth_row.pair}_B"].values
    ra, rb = a / a[0] * 100, b / b[0] * 100
    lo, hi = min(ra.min(), rb.min()) * 0.98, max(ra.max(), rb.max()) * 1.02
    n = len(a)

    def xy(i, v):
        x = PAD + (W - 2 * PAD) * i / (n - 1)
        y = (H - PAD) - (H - 2 * PAD) * (v - lo) / (hi - lo)
        return x, y

    def path(series):
        return "M" + " L".join(f"{xy(i, v)[0]:.1f},{xy(i, v)[1]:.1f}" for i, v in enumerate(series))

    parts = [f'<svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="{html.escape(title)}">',
             f'<rect width="{W}" height="{H}" fill="{PAPER}"/>',
             f'<line x1="{PAD}" y1="{H-PAD}" x2="{W-PAD}" y2="{H-PAD}" stroke="{INK}" stroke-width="1"/>',
             f'<path d="{path(ra)}" fill="none" stroke="{COBALT}" stroke-width="2"/>',
             f'<path d="{path(rb)}" fill="none" stroke="{AMBER}" stroke-width="2"/>']
    bd = truth_row.break_day
    if bd is not None and not pd.isna(bd):
        bx, _ = xy(int(bd), lo)
        parts.append(f'<line x1="{bx:.1f}" y1="{PAD}" x2="{bx:.1f}" y2="{H-PAD}" stroke="{VERMILION}" stroke-width="2" stroke-dasharray="6 4"/>')
        parts.append(f'<text x="{bx+6:.1f}" y="{PAD+12}" font-size="13" fill="{VERMILION}" font-family="IBM Plex Mono, monospace">planted break, day {int(bd)}</text>')
    parts.append(f'<text x="{PAD}" y="{PAD-14}" font-size="14" fill="{INK}" font-family="IBM Plex Mono, monospace">'
                 f'<tspan fill="{COBALT}">stock A</tspan>  <tspan fill="{AMBER}">stock B</tspan>  rebased to 100</text>')
    parts.append("</svg>")
    return '<div class="chart">' + "".join(parts) + '</div>' + f'<p class="note">{html.escape(note)}</p>'


def main(out_dir: Path | None = None) -> Path:
    uni = json.loads((ROOT / "results" / "tether_universe.json").read_text())
    bfs = json.loads((ROOT / "results" / "tether_bfs.json").read_text())
    spec = UniverseSpec(seed=0, spread_phi=0.90)
    prices, truth = generate(spec)
    stable = truth[truth.kind == "true"].iloc[0]
    broken = truth[truth.kind == "broken"].iloc[0]
    fast = uni["settings"]["faster_phi_0.90"]["score"]
    bf = bfs["settings"]["faster_phi_0.90"]
    m = bf["models"]

    def row(name, x):
        return f"<tr><td>{name}</td><td>{x['brier']:.4f}</td><td>{x['log_loss']:.4f}</td><td>{x['ece']:.4f}</td></tr>"

    ci = bf["bootstrap"]["brier_bfs_minus_base_rate"]["ci95"]
    page = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>TETHER: pairs forming, stretching and breaking (SYNTHETIC)</title>
<style>
  :root {{ --ink:{INK}; --paper:{PAPER}; --cobalt:{COBALT}; --amber:{AMBER}; --vermilion:{VERMILION}; }}
  html, body {{ margin:0; background:var(--paper); color:var(--ink);
    font-family:"IBM Plex Sans", system-ui, sans-serif; line-height:1.5; }}
  main {{ max-width:960px; margin:0 auto; padding:40px 20px 80px; }}
  h1 {{ font-family:"Space Grotesk", "IBM Plex Sans", sans-serif; font-size:44px; margin:0 0 6px; letter-spacing:-0.02em; }}
  h2 {{ font-family:"Space Grotesk", sans-serif; font-size:26px; margin:48px 0 8px; }}
  .tag {{ display:inline-block; font-family:"IBM Plex Mono", monospace; font-size:12px; letter-spacing:.08em;
    border:1px solid var(--ink); padding:2px 8px; margin-right:6px; }}
  .lede {{ font-size:18px; max-width:720px; }}
  .note {{ font-size:14px; margin:6px 0 0; }}
  table {{ border-collapse:collapse; width:100%; font-family:"IBM Plex Mono", monospace; font-size:14px; }}
  th, td {{ text-align:left; padding:6px 8px; border-bottom:1px solid var(--ink); }}
  .verdict {{ border-left:6px solid var(--vermilion); padding:8px 16px; background:#fff; }}
  .chart {{ overflow-x:auto; }}
  svg {{ display:block; border:1px solid var(--ink); min-width:640px; width:100%; height:auto; }}
  footer {{ margin-top:64px; font-size:13px; }}
  @media (prefers-reduced-motion: reduce) {{ * {{ animation:none !important; transition:none !important; }} }}
</style></head>
<body><main>
<p><span class="tag">SYNTHETIC</span><span class="tag">first scene</span></p>
<h1>Tether</h1>
<p class="lede">Two stocks that move together can drift apart. These two views use a generated market with known answers, so
we can see what the test sees and what really happened. Nothing here is trading advice.</p>

<h2>A pair that holds</h2>
{pair_svg(prices, stable, "A stable synthetic pair", "Stock B is stock A times a fixed ratio, plus a spread that snaps back to its average. The spread never breaks in this sample.")}

<h2>A pair that breaks</h2>
{pair_svg(prices, broken, "A synthetic pair that breaks", f"The planted link ends on day {int(broken.break_day)}. Afterwards the spread wanders with no pull back, so the two stocks drift apart for good.")}

<h2>What the plain test finds</h2>
<p>On the same generated universe, the standard cointegration test (Engle-Granger, 250-day window) finds the planted links only part of the time.</p>
<table><tr><th>Setting</th><th>True pairs flagged</th><th>Fake pairs flagged (false alarms)</th><th>Broken pairs flagged before the break</th></tr>
<tr><td>faster spreads (persistence 0.90)</td><td>{fast['true']['flag_rate']:.0%}</td><td>{fast['fake']['false_detection_rate']:.0%}</td><td>{fast['broken']['flag_rate_before_break']:.0%}</td></tr></table>

<h2>Can the Bond Fragility Score beat the simple baselines?</h2>
<p class="verdict"><strong>No, not clearly.</strong> On the later part of the generated history, the score is about as good as guessing the base rate. The 95% interval for its Brier advantage over the base rate runs from {ci[0]:+.4f} to {ci[1]:+.4f}, which includes zero.</p>
<table><tr><th>Model</th><th>Brier (lower is better)</th><th>Log loss</th><th>Calibration error</th></tr>
{row("Bond Fragility Score", m['bfs'])}{row("p-value only", m['pvalue'])}{row("Base rate", m['base_rate'])}</table>
<p class="note">Test rows: {bf['rows']['test']}, breaks in test: {bf['rows']['test_positives']}. Source: results/tether_bfs.json.</p>

<footer>
Built from code in this repository. Every number on this page is SYNTHETIC. Not built yet: the other eight scenes, 3D views, sound,
the engine, and the research paper. Sources: scripts/build_tether_site.py, results/tether_universe.json, results/tether_bfs.json.
</footer>
</main></body></html>
"""
    out = Path(out_dir) if out_dir else ROOT / "site"
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(page)
    return out / "index.html"


if __name__ == "__main__":
    print("wrote", main())
