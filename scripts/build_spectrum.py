"""Build the TETHER Spectrum scene (REAL, development period only).

Three views, as defined by the user:
  1. Spread of luck: Sharpe of every logged trial (results/trials.jsonl).
  2. Spectrum of spreads: distribution of reversion half-lives of the pairs
     the distance method accepted (results/study.json, window_log).
  3. Sector spectrum: accepted pair-windows per sector, with median half-life.

Writes results/spectrum.json and site/spectrum.html. Everything is read from
saved results and config.yaml. Nothing is simulated on this page.
"""
from __future__ import annotations

import html
import json
import statistics
from collections import Counter, defaultdict
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
SITE = ROOT / "site"

INK = "#0A1128"
PAPER = "#F5F7FB"
COBALT = "#4C6FFF"
AMBER = "#FFB020"
VERMILION = "#FF4D4D"
GREY = "#9AA3B8"


def compute() -> dict:
    study = json.loads((RES / "study.json").read_text())
    trials = [json.loads(line) for line in (RES / "trials.jsonl").read_text().splitlines() if line.strip()]
    cfg = yaml.safe_load((ROOT / "config.yaml").read_text())
    sectors = cfg["data"]["sectors"]
    sector_of = {t: s for s, members in sectors.items() for t in members}

    windows = study["dev_selected_pairs_per_window"]["distance"]
    accepted = []  # (window_start, x, y, eg_p, half_life, sector)
    for w in windows:
        for x, y, eg_p, hl in w["pairs"]:
            sx, sy = sector_of.get(x), sector_of.get(y)
            assert sx == sy, f"cross-sector pair {x}-{y}"
            accepted.append({"window": w["test_start"][:10], "x": x, "y": y,
                             "eg_p": eg_p, "half_life": hl, "sector": sx})

    # View 1: every logged trial
    view1 = [{"method": t["method"], "entry": t["entry"], "stop": t["stop"],
              "sharpe": round(t["sharpe"], 4)} for t in trials]
    eg = [t["sharpe"] for t in view1 if t["method"] == "engle_granger"]

    # View 2: half-life distribution
    hls = [a["half_life"] for a in accepted]
    edges = list(range(8, 18))  # 1-day bins, 8 to 17
    bins = Counter()
    for h in hls:
        b = min(int(h), 17) if h < 18 else 17
        bins[b] += 1
    view2 = {"n": len(hls), "min": min(hls), "median": statistics.median(hls), "max": max(hls),
             "bins": [{"from": b, "to": b + 1, "count": bins.get(b, 0)} for b in edges]}

    # View 3: per sector
    per_sector = defaultdict(list)
    for a in accepted:
        per_sector[a["sector"]].append(a["half_life"])
    view3 = []
    for s in sectors:
        hl_list = per_sector.get(s, [])
        view3.append({"sector": s, "pair_windows": len(hl_list),
                      "median_half_life": round(statistics.median(hl_list), 1) if hl_list else None,
                      "members": len(sectors[s])})
    view3.sort(key=lambda r: (-r["pair_windows"], r["sector"]))

    empty_windows = sum(1 for w in windows if not w["pairs"])
    return {
        "label": "REAL",
        "scope": f"development windows, {len(windows)} windows, {len(accepted)} accepted pair-windows",
        "view1_spread_of_luck": {
            "trials": view1,
            "n_trials": len(view1),
            "best": max(view1, key=lambda r: r["sharpe"]),
            "worst": min(view1, key=lambda r: r["sharpe"]),
            "engle_granger_range": [min(eg), max(eg)],
            "note": "The Engle-Granger entry 2.0, stop 4.0 is logged twice (default run and grid); the count of 15 includes it twice (DECISIONS R3-20).",
        },
        "view2_spectrum_of_spreads": {
            **view2,
            "definition": "Spectrum here means the spread of reversion half-lives (days) across accepted pairs. It is not a frequency transform.",
            "empty_windows": empty_windows,
            "n_windows": len(windows),
        },
        "view3_sector_spectrum": view3,
        "pairs": accepted,
        "caveat": "Small sample: 23 pair-windows across 17 windows, and 8 windows had no accepted pair. Results are development-period only.",
    }


def _svg_view1(d: dict) -> str:
    W, H = 720, 300
    x0, x1, y0 = 120, 690, 60
    vmin, vmax = -0.7, 0.6
    def xp(v): return x0 + (v - vmin) / (vmax - vmin) * (x1 - x0)
    methods = ["distance", "ou_bertram", "copula", "pca", "engle_granger", "kalman"]
    labels = {"distance": "Distance", "ou_bertram": "OU bands", "copula": "Copula",
              "pca": "PCA", "engle_granger": "Engle-Granger", "kalman": "Kalman"}
    out = [f'<svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="Sharpe of every logged trial, by method">']
    out.append(f'<line x1="{xp(0)}" y1="{y0-20}" x2="{xp(0)}" y2="{y0+len(methods)*36}" stroke="{INK}" stroke-dasharray="3 3"/>')
    for v in (-0.6, -0.4, -0.2, 0, 0.2, 0.4):
        out.append(f'<text x="{xp(v)}" y="{H-10}" font-size="11" text-anchor="middle" fill="#4A5573">{v:+.1f}</text>')
    for i, m in enumerate(methods):
        y = y0 + i * 36
        out.append(f'<text x="{x0-10}" y="{y+5}" font-size="13" text-anchor="end" fill="{INK}">{labels[m]}</text>')
        out.append(f'<line x1="{x0}" y1="{y}" x2="{x1}" y2="{y}" stroke="#E3E8F3"/>')
        for k, t in enumerate([t for t in d["trials"] if t["method"] == m]):
            col = COBALT if m == "distance" else GREY
            tip = f'{labels[m]} entry {t["entry"]}, stop {t["stop"]}: Sharpe {t["sharpe"]:+.3f}'
            out.append(
                f'<circle cx="{xp(t["sharpe"]):.1f}" cy="{y}" r="6" fill="{col}" opacity="0.9" '
                f'class="dot" style="animation-delay:{0.05*k + 0.1*i:.2f}s"><title>{html.escape(tip)}</title></circle>'
            )
    out.append("</svg>")
    return "".join(out)


def _svg_view2(d: dict) -> str:
    W, H = 720, 260
    x0, y0, bw_max, ph = 70, 30, 620, 180
    bins = d["view2_spectrum_of_spreads"]["bins"]
    cmax = max(b["count"] for b in bins) or 1
    bw = bw_max / len(bins)
    out = [f'<svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="Histogram of reversion half-lives">']
    for i, b in enumerate(bins):
        h = ph * b["count"] / cmax
        x = x0 + i * bw
        y = y0 + ph - h
        tip = f'Half-life {b["from"]} to {b["to"]} days: {b["count"]} pair-windows'
        out.append(
            f'<rect x="{x+3:.1f}" y="{y:.1f}" width="{bw-6:.1f}" height="{h:.1f}" fill="{COBALT}" '
            f'class="bar" style="animation-delay:{0.06*i:.2f}s"><title>{html.escape(tip)}</title></rect>'
        )
        if b["count"]:
            out.append(f'<text x="{x+bw/2:.1f}" y="{y-6:.1f}" font-size="11" text-anchor="middle" fill="{INK}">{b["count"]}</text>')
        out.append(f'<text x="{x+bw/2:.1f}" y="{y0+ph+16}" font-size="11" text-anchor="middle" fill="#4A5573">{b["from"]}</text>')
    out.append(f'<line x1="{x0}" y1="{y0+ph}" x2="{x0+bw_max}" y2="{y0+ph}" stroke="{INK}"/>')
    out.append(f'<text x="{x0+bw_max/2}" y="{H-6}" font-size="12" text-anchor="middle" fill="#4A5573">half-life in trading days</text>')
    out.append("</svg>")
    return "".join(out)


def _svg_view2b(sv: dict) -> str:
    W, H = 720, 260
    x0, bw_max, y0 = 120, 560, 30
    bands = [f"{lo}-{hi}d" for lo, hi in sv["bands_days"]]
    labels = {"2-10d": "2 to 10 days", "10-40d": "10 to 40 days", "40-126d": "40 to 126 days"}
    out = [f'<svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="Share of spread power by period band, accepted pairs against control">']
    for i, b in enumerate(bands):
        y = y0 + i * 70
        for j, (name, grp, col) in enumerate([("accepted", sv["accepted"], COBALT), ("control", sv["control"], GREY)]):
            v = grp[b]
            w = bw_max * v
            yy = y + j * 26
            tip = f"{name}: {v*100:.1f}% of spread power in {labels[b]} (mean over {grp['n']} series)"
            out.append(f'<rect x="{x0}" y="{yy}" width="{w:.1f}" height="20" rx="4" fill="{col}" class="bar" style="animation-delay:{0.1*i+0.05*j:.2f}s"><title>{html.escape(tip)}</title></rect>')
            out.append(f'<text x="{x0+w+8:.1f}" y="{yy+15}" font-size="12" fill="{INK}">{name} {v*100:.1f}%</text>')
        out.append(f'<text x="{x0-10}" y="{y+18}" font-size="13" text-anchor="end" fill="{INK}">{labels[b]}</text>')
    out.append("</svg>")
    return "".join(out)


def _svg_view3(d: dict) -> str:
    rows = d["view3_sector_spectrum"]
    W, H = 720, 40 + 34 * len(rows)
    x0, bw_max = 170, 380
    cmax = max(r["pair_windows"] for r in rows) or 1
    out = [f'<svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="Accepted pair-windows by sector">']
    for i, r in enumerate(rows):
        y = 20 + i * 34
        w = bw_max * r["pair_windows"] / cmax
        hl = "no pairs" if r["median_half_life"] is None else f'median half-life {r["median_half_life"]} d'
        tip = f'{r["sector"]}: {r["pair_windows"]} accepted pair-windows, {hl}, {r["members"]} members'
        out.append(f'<text x="{x0-10}" y="{y+14}" font-size="13" text-anchor="end" fill="{INK}">{r["sector"]}</text>')
        out.append(
            f'<rect x="{x0}" y="{y}" width="{max(w,0):.1f}" height="20" rx="4" fill="{AMBER if r["pair_windows"] else "#E3E8F3"}" '
            f'class="bar" style="animation-delay:{0.08*i:.2f}s"><title>{html.escape(tip)}</title></rect>'
        )
        out.append(f'<text x="{x0+w+8:.1f}" y="{y+15}" font-size="12" fill="{INK}">{r["pair_windows"]} · {hl}</text>')
    out.append("</svg>")
    return "".join(out)


def build_html(d: dict) -> str:
    v1, v2, v3 = d["view1_spread_of_luck"], d["view2_spectrum_of_spreads"], d["view3_sector_spectrum"]
    sv = json.loads((RES / "spectral_view.json").read_text())
    dif = sv["slow_band_difference_accepted_minus_control"]
    takeaway2b = (
        f"Accepted pairs do not show more slow-moving power than random partners. "
        f"Difference in the 40 to 126 day band: {dif['estimate']*100:+.1f} points, 95% interval {dif['ci95_bootstrap'][0]*100:+.1f} to {dif['ci95_bootstrap'][1]*100:+.1f}, which includes zero. "
        f"Spreads are dominated by the slowest band, which is also the least resolved over a 126-day window."
    )
    maths2b = json.dumps({"accepted": sv["accepted"], "control": sv["control"], "difference": dif}, indent=1)
    best, worst = v1["best"], v1["worst"]
    eg_lo, eg_hi = v1["engle_granger_range"]
    eg_range = eg_hi - eg_lo
    takeaway1 = (
        f"Across {v1['n_trials']} logged trials, Sharpe runs from {worst['sharpe']:+.2f} to {best['sharpe']:+.2f}. "
        f"Engle-Granger alone spans {eg_range:.2f} across its settings, so the settings chosen can change the verdict."
    )
    takeaway2 = (
        f"Accepted pairs revert fast: half-lives run from {v2['min']} to {v2['max']} trading days, median {v2['median']:.1f}. "
        f"This is {v2['n']} pair-windows; {v2['empty_windows']} of {v2['n_windows']} windows had no accepted pair."
    )
    top = v3[0]
    takeaway3 = (
        f"Pairs come from within sectors only. {top['sector']} gives the most pair-windows ({top['pair_windows']}). "
        f"Private banks and autos give the fewest. Counts are small, so no sector result is conclusive."
    )
    css = f"""
body{{margin:0;background:{PAPER};color:{INK};font-family:'IBM Plex Sans',Helvetica,Arial,sans-serif;line-height:1.5}}
main{{max-width:880px;margin:0 auto;padding:28px 20px 60px}}
h1{{font-family:'Space Grotesk',Helvetica,Arial,sans-serif;font-size:30px;margin:0 0 6px}}
h2{{font-family:'Space Grotesk',Helvetica,Arial,sans-serif;font-size:21px;margin:36px 0 6px}}
.tag{{display:inline-block;background:{COBALT};color:#fff;border-radius:12px;padding:2px 10px;font-size:12px;font-weight:700;letter-spacing:.06em}}
.card{{background:#fff;border-radius:12px;padding:18px 20px;margin:12px 0;box-shadow:0 1px 2px rgba(10,17,40,.06)}}
.take{{font-size:16px;margin:8px 0 0}}
.src{{font-size:13px;color:#4A5573}}
.src a{{color:{COBALT}}}
details{{margin-top:10px;font-size:14px}}
summary{{cursor:pointer;color:{COBALT};font-weight:600}}
pre{{background:{PAPER};padding:10px;border-radius:8px;overflow:auto;font-size:12px}}
.dot,.bar{{transform-box:fill-box;transform-origin:center;animation:pop .7s ease-out both}}
.bar{{transform-origin:left center}}
@keyframes pop{{from{{opacity:0;transform:scale(.4)}}to{{opacity:1;transform:scale(1)}}}}
@media (prefers-reduced-motion: reduce){{.dot,.bar{{animation:none}}}}
"""
    maths1 = json.dumps({k: v1[k] for k in ("n_trials", "best", "worst", "engle_granger_range")}, indent=1)
    maths2 = json.dumps({k: v2[k] for k in ("n", "min", "median", "max", "empty_windows", "n_windows")}, indent=1)
    maths3 = json.dumps(v3, indent=1)
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>TETHER: Spectrum</title><style>{css}</style></head>
<body><main>
<span class="tag">REAL · development period only</span>
<h1>Spectrum</h1>
<p>Three views of the same development results: how much luck is in the settings, how fast the accepted pairs revert, and where in the market the pairs come from.</p>

<h2>1. Spread of luck</h2>
<div class="card">
<p class="src">Each dot is one logged trial. Blue is the distance method. Grey is the other methods. Hover a dot for its settings.</p>
{_svg_view1(v1)}
<p class="take">{takeaway1}</p>
<details><summary>Show the maths</summary><pre>{html.escape(maths1)}</pre>
<p class="src">{html.escape(v1["note"])}</p></details>
</div>

<h2>2. Spectrum of spreads</h2>
<div class="card">
<p class="src">Each bar counts accepted pair-windows by reversion half-life. Hover a bar for its range.</p>
{_svg_view2(d)}
<p class="take">{takeaway2}</p>
<details><summary>Show the maths</summary><pre>{html.escape(maths2)}</pre>
<p class="src">{html.escape(v2["definition"])}</p></details>
</div>

<h2>2b. Frequency view of spreads</h2>
<div class="card">
<p class="src">Share of spread power in three period bands. Accepted pairs against 5 random partners per window (control). Hover a bar for its value.</p>
{_svg_view2b(sv)}
<p class="take">{takeaway2b}</p>
<details><summary>Show the maths</summary><pre>{html.escape(maths2b)}</pre>
<p class="src">{html.escape(sv["construction"])}. {html.escape(sv["limitation"])}</p></details>
</div>

<h2>3. Sector spectrum</h2>
<div class="card">
<p class="src">Accepted pair-windows per sector. The label shows the count and the median half-life.</p>
{_svg_view3(d)}
<p class="take">{takeaway3}</p>
<details><summary>Show the maths</summary><pre>{html.escape(maths3)}</pre></details>
</div>

<p class="src">{html.escape(d["caveat"])} Source: <code>results/study.json</code>, <code>results/trials.jsonl</code>, <code>config.yaml</code>. Build: <code>scripts/build_spectrum.py</code>. No trade advice; no profit claim.</p>
</main></body></html>
"""


def main() -> None:
    d = compute()
    (RES / "spectrum.json").write_text(json.dumps(d, indent=1))
    (SITE / "spectrum.html").write_text(build_html(d))
    print("wrote results/spectrum.json and site/spectrum.html")


if __name__ == "__main__":
    main()
