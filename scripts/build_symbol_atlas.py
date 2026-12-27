"""Symbol Atlas scene (label: REAL, development period only; survivorship caveat).

Each stock in the study universe as one point: annualised volatility (x) against maximum
peak-to-trough drawdown (y), on development dates only. The last HOLDOUT_DAYS rows, which the
study keeps aside, are removed first. The universe is the study's own (load_study_panel), so
TMPV, VEDL and the index ^NSEI are excluded exactly as in the study.
Needs data_cache/prices.duckdb (git-ignored); the committed JSON and HTML are the artifacts.
Writes site/symbol_atlas.html and results/symbol_atlas.json.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from jodicheck.config import load_config  # noqa: E402
from jodicheck.study import HOLDOUT_DAYS, load_study_panel  # noqa: E402

INK, PAPER, COBALT, VERM = "#0A1128", "#F5F7FB", "#4C6FFF", "#FF4D4D"


def atlas_table(panel: pd.DataFrame) -> pd.DataFrame:
    dev = panel.iloc[:-HOLDOUT_DAYS]
    rows = []
    for t in dev.columns:
        if t == "^NSEI":
            continue
        px = dev[t].dropna()
        r = np.log(px).diff().dropna()
        vol = float(r.std(ddof=1) * np.sqrt(252))
        peak = px.cummax()
        mdd = float((px / peak - 1).min())
        rows.append({"symbol": t, "vol_ann": vol, "max_drawdown": mdd, "n_days": int(len(px))})
    return pd.DataFrame(rows).sort_values("vol_ann", ascending=False).reset_index(drop=True)


def main() -> None:
    cfg = load_config().raw
    panel, _, flagged = load_study_panel(cfg)
    tab = atlas_table(panel)
    lo_v, hi_v = tab["vol_ann"].min(), tab["vol_ann"].max()
    hi_row = tab.iloc[0]
    lo_row = tab.iloc[-1]
    worst = tab.sort_values("max_drawdown").iloc[0]
    # Data checks on every stock: largest one-day moves, so unadjusted jumps are visible, not hidden.
    moves = []
    for t in panel.columns:
        if t == "^NSEI":
            continue
        r = np.log(panel[t].dropna()).diff().dropna()
        if len(r):
            moves.append({"symbol": t, "date": str(r.abs().idxmax().date()), "move": float(np.expm1(r.loc[r.abs().idxmax()]))})
    biggest = sorted(moves, key=lambda m: -abs(m["move"]))[:3]
    takeaway = (f"Across {len(tab)} stocks in the development period, annualised volatility runs from "
                f"{lo_v:.0%} ({lo_row['symbol']}) to {hi_v:.0%} ({hi_row['symbol']}). The deepest fall was "
                f"{worst['max_drawdown']:.0%} ({worst['symbol']}).")
    data = {"label": "REAL", "scope": "development period only; current constituents (survivorship bias)",
            "holdout_days_removed": HOLDOUT_DAYS, "excluded": flagged, "n_symbols": int(len(tab)),
            "takeaway": takeaway, "largest_one_day_moves": biggest,
            "rows": tab.round(6).to_dict(orient="records")}
    (ROOT / "results" / "symbol_atlas.json").write_text(json.dumps(data, indent=2))

    W, H, L, R, T, B = 760, 440, 70, 30, 30, 60
    pw, ph = W - L - R, H - T - B
    vmin, vmax = 0.0, float(tab["vol_ann"].max()) * 1.05
    dmin, dmax = float(tab["max_drawdown"].min()) * 1.05, 0.0
    X = lambda v: L + (v - vmin) / (vmax - vmin) * pw  # noqa: E731
    Y = lambda d: T + (dmax - d) / (dmax - dmin) * ph  # noqa: E731  (0% at top, deepest fall at bottom)
    parts = [f'<svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-labelledby="sa-title">',
             '<title id="sa-title">Each dot is one stock: volatility against maximum drawdown, development period</title>']
    for v in np.linspace(vmin, vmax, 6):
        parts.append(f'<text x="{X(v):.1f}" y="{H - B + 20}" font-size="12" text-anchor="middle" fill="{INK}" '
                     f'font-family="IBM Plex Mono, monospace">{v:.0%}</text>')
    for d in np.linspace(dmin, dmax, 5):
        parts.append(f'<text x="{L - 8}" y="{Y(d) + 4:.1f}" font-size="12" text-anchor="end" fill="{INK}" '
                     f'font-family="IBM Plex Mono, monospace">{d:.0%}</text>')
    parts.append(f'<text x="{L + pw / 2}" y="{H - 14}" font-size="13" text-anchor="middle" fill="{INK}" '
                 f'font-family="IBM Plex Sans, sans-serif">annualised volatility (development period)</text>')
    parts.append(f'<text x="14" y="{T + ph / 2}" font-size="13" fill="{INK}" font-family="IBM Plex Sans, sans-serif" '
                 f'transform="rotate(-90 14 {T + ph / 2})" text-anchor="middle">maximum drawdown</text>')
    label_set = {hi_row["symbol"], lo_row["symbol"], worst["symbol"]}
    for _, r in tab.iterrows():
        x, y = X(r["vol_ann"]), Y(r["max_drawdown"])
        parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="{COBALT}" fill-opacity="0.8">'
                     f'<title>{r["symbol"]}: volatility {r["vol_ann"]:.0%}, max drawdown {r["max_drawdown"]:.0%}</title></circle>')
        if r["symbol"] in label_set:
            # Left of the dot for the deepest fall, so it does not collide with the volatility label.
            anchor, dx, dy = ("end", -8, 4) if r["symbol"] == worst["symbol"] else ("start", 8, 4)
            if r["symbol"] == hi_row["symbol"]:
                dy = 18
            parts.append(f'<text x="{x + dx:.1f}" y="{y + dy:.1f}" font-size="12" text-anchor="{anchor}" fill="{INK}" '
                         f'font-family="IBM Plex Mono, monospace">{r["symbol"]}</text>')
    parts.append("</svg>")
    html = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>TETHER: Symbol Atlas (REAL, development period)</title>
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
<h1>Symbol Atlas: the stocks in the study</h1>
<p class="takeaway">{takeaway}</p>
<figure style="margin:0">{''.join(parts)}
<figcaption style="font-size:14px">Each dot is one stock. Hover for its numbers. The labelled dots are the most volatile, the least volatile and the deepest fall.</figcaption></figure>
<details><summary>Show the maths</summary>
<p>Volatility: standard deviation of daily log returns times the square root of 252. Maximum drawdown: the worst fall from a running peak of the close.
Dates: development period only; the last {HOLDOUT_DAYS} trading days are removed, as in the study.</p>
<p>Data check, not yet verified against a corporate-actions list. Largest one-day moves in the whole panel: {'; '.join(f"{m['symbol']} {m['date']} {m['move']:+.0%}" for m in biggest)}.
The UNIONBANK drawdown is a slow fall with many large down days (no single day worse than about -14%).
Checked against news reports: the 2017-10-25 public-sector bank rally was a real event (government recapitalisation package), and IndusInd's +45% on 2020-03-26 is the real 26 March 2020 rebound, which news reports also give as +45%.
The price cache holds yfinance adjusted closes, so its levels differ from quoted prices (UNIONBANK's May 2020 low is 19.17 here, against about 22.65 quoted). Drawdown magnitudes are roughly consistent with quoted prices (about -90% here, about -91% on quoted levels). Not an exact match.</p>
<p>Caveat: the universe is today's constituents, so stocks that left the index are missing (survivorship bias, stated in the README).
Excluded as in the study: {', '.join(flagged) if flagged else 'none'}, and the index ^NSEI.</p>
<p>Source: <code>scripts/build_symbol_atlas.py</code>, <code>results/symbol_atlas.json</code>, <code>data_cache/prices.duckdb</code> (git-ignored).</p></details>
</main></body></html>"""
    (ROOT / "site" / "symbol_atlas.html").write_text(html)
    print(takeaway, "| n =", len(tab), "| excluded:", flagged)


if __name__ == "__main__":
    main()
