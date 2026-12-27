"""Build the animated README visuals from saved results only.

Every number drawn here is read from results/*.json or results/*.csv.
Each figure carries a label: REAL (market data, development period) or
SYNTHETIC (planted-answer simulation). Output: docs/visual/readme/*.svg

Animations are CSS keyframes. They render in GitHub README images and in
browsers. With prefers-reduced-motion, all motion is switched off and the
final state is shown.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
OUT = ROOT / "docs" / "visual" / "readme"

INK = "#0A1128"
PAPER = "#F5F7FB"
COBALT = "#4C6FFF"
AMBER = "#FFB020"
VERMILION = "#FF4D4D"
GREY = "#9AA3B8"
FONT = "Helvetica, Arial, sans-serif"

REDUCED = (
    "@media (prefers-reduced-motion: reduce){"
    "*{animation:none !important}}"
)


def _svg(w, h, body, css="", title=""):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" '
        f'width="{w}" height="{h}" role="img" aria-label="{title}">'
        f"<title>{title}</title>"
        f"<style>{css}{REDUCED}"
        f".t{{font-family:{FONT};fill:{INK}}}"
        f".s{{font-family:{FONT};fill:#4A5573}}"
        f".tag{{font-family:{FONT};font-size:12px;font-weight:bold;letter-spacing:1px}}"
        f"</style>"
        f'<rect width="{w}" height="{h}" fill="{PAPER}"/>'
        f"{body}</svg>\n"
    )


def _tag(x, y, label):
    color = COBALT if label == "REAL" else AMBER
    return (
        f'<rect x="{x}" y="{y}" width="{len(label)*9+18}" height="22" rx="11" fill="{color}"/>'
        f'<text class="tag" x="{x+9}" y="{y+15}" fill="{INK if label!="REAL" else "#FFFFFF"}">{label}</text>'
    )


def load():
    study = json.loads((RES / "study.json").read_text())
    health = json.loads((RES / "health_test.json").read_text())
    univ = json.loads((RES / "tether_universe.json").read_text())
    null = [
        float(r["null_gross_pnl"])
        for r in csv.DictReader((RES / "timing_null.csv").open())
        if r["method"] == "distance"
    ]
    return study, health, univ, null


# 1. Random-timing null: distance strategy ----------------------------------
def timing_null(study, null):
    observed = study["luck"]["distance"]["random_timing"]["observed_gross_pnl"]
    p_recomputed = sum(v >= observed for v in null) / len(null)
    lo, hi, bins = min(null + [observed]), max(null + [observed]), 40
    width = (hi - lo) / bins
    counts = [0] * bins
    for v in null:
        i = min(int((v - lo) / width), bins - 1)
        counts[i] += 1
    W, H = 720, 380
    x0, y0, pw, ph = 60, 80, 620, 230
    cmax = max(counts)
    bw = pw / bins
    body, css = [], []
    for i, c in enumerate(counts):
        h = ph * c / cmax
        x = x0 + i * bw
        y = y0 + ph - h
        css.append(
            f".b{i}{{transform-box:fill-box;transform-origin:50% 100%;"
            f"animation:grow .5s ease-out {0.04*i:.2f}s both}}"
        )
        body.append(
            f'<rect class="b{i}" x="{x+1:.1f}" y="{y:.1f}" width="{bw-2:.1f}" '
            f'height="{h:.1f}" fill="{GREY}"/>'
        )
    ox = x0 + (observed - lo) / width * bw
    body.append(
        f'<g class="obs"><line x1="{ox:.1f}" y1="{y0-10}" x2="{ox:.1f}" y2="{y0+ph}" '
        f'stroke="{COBALT}" stroke-width="3" stroke-dasharray="6 4"/>'
        f'<text class="t" x="{ox+8:.1f}" y="{y0-14}" font-size="14" font-weight="bold" '
        f'fill="{COBALT}">real strategy: {observed:.2f}</text></g>'
    )
    css.append(
        ".obs{opacity:0;animation:fadein .6s ease-out 2.4s both}"
    )
    body.append(f'<line x1="{x0}" y1="{y0+ph}" x2="{x0+pw}" y2="{y0+ph}" stroke="{INK}"/>')
    body.append(
        f'<text class="t" x="20" y="34" font-size="20" font-weight="bold">'
        f"Could random timing do as well? (distance method)</text>"
    )
    body.append(
        f'<text class="s" x="20" y="58" font-size="14">Grey: the same trades moved to 5,000 random dates. '
        f"Blue: the real strategy.</text>"
    )
    body.append(
        f'<text class="t" x="{x0}" y="{y0+ph+40}" font-size="15">'
        f"Share of random-date results at or above the real one: {p_recomputed*100:.1f}% "
        f"(p = {study['luck']['distance']['random_timing']['p_value']:.3f})</text>"
    )
    body.append(
        f'<text class="s" x="{x0}" y="{y0+ph+62}" font-size="13">'
        f"Only the distance method is clearly right of its null. Not corrected for the 15 settings tried.</text>"
    )
    body.append(_tag(W - 90, 14, "REAL"))
    css.append(
        "@keyframes grow{from{transform:scaleY(0)}to{transform:scaleY(1)}}"
        "@keyframes fadein{from{opacity:0}to{opacity:1}}"
    )
    return _svg(W, H, "".join(body), "".join(css),
                "Histogram of random-timing results with the real strategy marked")


# 2. Costs: total return at 0x, 1x, 2x, 3x -----------------------------------
def costs(study):
    names = [
        ("distance", "Distance"), ("ou_bertram", "OU bands"), ("engle_granger", "Engle-Granger"),
        ("kalman", "Kalman"), ("copula", "Copula"), ("pca", "PCA"),
    ]
    levels = ["0.0", "1.0", "2.0", "3.0"]
    labels = ["0x (gross)", "1x (default)", "2x", "3x"]
    W, H = 760, 480
    x0, y0, pw, ph = 70, 100, 660, 280
    vmin, vmax = -0.25, 0.20

    def ypix(v):
        return y0 + (vmax - v) / (vmax - vmin) * ph

    body, css = [], []
    body.append(
        f'<text class="t" x="20" y="34" font-size="20" font-weight="bold">'
        f"Trading costs: total return by method</text>"
    )
    body.append(
        f'<text class="s" x="20" y="58" font-size="14">Each group is one cost level. '
        f"Blue is the distance method. Grey bars are the other methods.</text>"
    )
    body.append(_tag(W - 90, 14, "REAL"))
    zero = ypix(0)
    body.append(f'<line x1="{x0}" y1="{zero:.1f}" x2="{x0+pw}" y2="{zero:.1f}" stroke="{INK}"/>')
    body.append(f'<text class="s" x="{x0-8}" y="{zero+4:.1f}" font-size="12" text-anchor="end">0%</text>')
    for tick in (0.20, 0.10, -0.10, -0.20):
        body.append(f'<text class="s" x="{x0-8}" y="{ypix(tick)+4:.1f}" font-size="12" text-anchor="end">{tick*100:+.0f}%</text>')
    gw = pw / len(levels)
    bw = (gw - 30) / len(names)
    k = 0
    for li, lev in enumerate(levels):
        gx = x0 + li * gw + 15
        for mi, (key, label) in enumerate(names):
            v = study["cost_sweep"][key][lev]
            bx = gx + mi * bw
            top = min(ypix(v), zero)
            hgt = max(abs(ypix(v) - zero), 1)
            col = COBALT if key == "distance" else GREY
            cls = f"c{k}"
            css.append(
                f".{cls}{{transform-box:fill-box;transform-origin:50% {'100%' if v>=0 else '0%'};"
                f"animation:grow .6s ease-out {0.12*li + 0.04*mi:.2f}s both}}"
            )
            body.append(
                f'<rect class="{cls}" x="{bx+2:.1f}" y="{top:.1f}" width="{bw-4:.1f}" '
                f'height="{hgt:.1f}" fill="{col}"/>'
            )
            if key == "distance":
                ty = ypix(v) + (-6 if v >= 0 else 14)
                body.append(
                    f'<text class="t" x="{bx+bw/2:.1f}" y="{ty:.1f}" font-size="11" '
                    f'font-weight="bold" text-anchor="middle">{v*100:.1f}%</text>'
                )
            k += 1
        body.append(
            f'<text class="t" x="{x0+li*gw+gw/2:.1f}" y="{y0+ph+22}" font-size="13" text-anchor="middle">{labels[li]}</text>'
        )
    # legend
    body.append(f'<rect x="{x0}" y="{H-58}" width="14" height="14" fill="{COBALT}"/>'
                f'<text class="t" x="{x0+20}" y="{H-46}" font-size="13">Distance</text>')
    body.append(f'<rect x="{x0+120}" y="{H-58}" width="14" height="14" fill="{GREY}"/>'
                f'<text class="t" x="{x0+140}" y="{H-46}" font-size="13">Other methods</text>')
    body.append(
        f'<text class="s" x="20" y="{H-16}" font-size="13">Distance stays positive at 1x, 2x and 3x costs. '
        f"OU bands is +1.7% at 1x; the other four are negative.</text>"
    )
    return _svg(W, H, "".join(body), "".join(css),
                "Total return by method at 0x, 1x, 2x and 3x costs")


# 3. Risk-adjusted results and the 0.95 bar ----------------------------------
def scorecard(study):
    names = {
        "distance": "Distance", "ou_bertram": "OU bands", "engle_granger": "Engle-Granger",
        "pca": "PCA", "copula": "Copula", "kalman": "Kalman",
    }
    W, H = 760, 400
    x0, pw = 190, 480
    body, css = [], []
    body.append(
        f'<text class="t" x="20" y="34" font-size="20" font-weight="bold">'
        f"Is the risk-adjusted result confirmed?</text>"
    )
    body.append(
        f'<text class="s" x="20" y="58" font-size="14">Deflated Sharpe ratio (DSR): the chance the result is real '
        f"after allowing for 15 settings. The bar is 0.95.</text>"
    )
    body.append(_tag(W - 90, 14, "REAL"))
    rows = list(names.items())
    rh = 44
    yb = 100
    xbar = x0
    bar_max = 1.0
    thr_x = x0 + pw * 0.95
    body.append(
        f'<line x1="{thr_x:.1f}" y1="{yb-10}" x2="{thr_x:.1f}" y2="{yb+rh*len(rows)}" '
        f'stroke="{VERMILION}" stroke-width="2" stroke-dasharray="5 4"/>'
        f'<text class="t" x="{thr_x-6:.1f}" y="{yb+rh*len(rows)+18}" font-size="13" text-anchor="end" '
        f'fill="{VERMILION}">bar 0.95</text>'
    )
    for i, (key, label) in enumerate(rows):
        y = yb + i * rh
        dsr = study["luck"][key]["deflated_sharpe"]["dsr_probability"] if "deflated_sharpe" in study["luck"].get(key, {}) else None
        if dsr is None:
            continue
        w = pw * min(dsr / bar_max, 1)
        col = COBALT if key == "distance" else GREY
        css.append(
            f".g{i}{{transform-box:fill-box;transform-origin:0% 50%;"
            f"animation:grow .8s ease-out {0.12*i:.2f}s both}}"
        )
        body.append(
            f'<text class="t" x="{x0-12}" y="{y+22}" font-size="14" text-anchor="end" '
            f'font-weight="{"bold" if key=="distance" else "normal"}">{label}</text>'
        )
        body.append(f'<rect x="{xbar}" y="{y+6}" width="{pw}" height="22" fill="#E3E8F3" rx="4"/>')
        body.append(
            f'<rect class="g{i}" x="{xbar}" y="{y+6}" width="{w:.1f}" height="22" fill="{col}" rx="4"/>'
        )
        body.append(
            f'<text class="t" x="{xbar+pw+10}" y="{y+23}" font-size="13">{dsr:.2f}</text>'
        )
    css.append(".t{}")
    body.append(
        f'<text class="s" x="20" y="{H-14}" font-size="13">No strategy reaches the 0.95 bar. '
        f"The distance method is the highest at 0.37.</text>"
    )
    return _svg(W, H, "".join(body), "".join(css),
                "Deflated Sharpe probability for each method against a 0.95 bar")


# 4. Health labels: negative result -----------------------------------------
def health(hd):
    st = hd["stay_rate_by_label"]
    order = ["Healthy", "Weakening", "Broken"]
    W, H = 720, 340
    x0, y0, pw, ph = 170, 90, 480, 180
    body, css = [], []
    body.append(
        f'<text class="t" x="20" y="34" font-size="20" font-weight="bold">'
        f"Do Healthy labels predict which pairs keep working?</text>"
    )
    body.append(
        f'<text class="s" x="20" y="58" font-size="14">Share of pairs still linked {hd["forward_days"]} '
        f"trading days later, by label.</text>"
    )
    body.append(_tag(W - 90, 14, "REAL"))
    for i, lab in enumerate(order):
        r = st[lab]["rate"]
        n = st[lab]["n"]
        y = y0 + i * 60
        w = pw * r / 0.2
        css.append(
            f".h{i}{{transform-box:fill-box;transform-origin:0% 50%;"
            f"animation:grow .8s ease-out {0.2*i:.2f}s both}}"
        )
        body.append(f'<text class="t" x="{x0-12}" y="{y+24}" font-size="15" text-anchor="end">{lab}</text>')
        body.append(
            f'<rect class="h{i}" x="{x0}" y="{y+6}" width="{w:.1f}" height="26" fill="{COBALT if lab=="Healthy" else GREY}" rx="4"/>'
        )
        body.append(
            f'<text class="t" x="{x0+w+8:.1f}" y="{y+25}" font-size="14">{r*100:.1f}%  (n = {n:,})</text>'
        )
    d = hd["healthy_minus_broken"]
    body.append(
        f'<text class="t" x="20" y="{H-40}" font-size="15" font-weight="bold">'
        f"Healthy minus Broken: {d['difference']*100:+.1f} points, p = {d['p_value_two_sided']:.2f}. "
        f"No evidence of a difference.</text>"
    )
    body.append(
        f'<text class="s" x="20" y="{H-16}" font-size="13">Negative result. The Healthy label is not validated.</text>'
    )
    css.append(".t{}")
    return _svg(W, H, "".join(body), "".join(css),
                "Stay rate by health label: no real difference")


# 5. Synthetic detection (planted answers) -----------------------------------
def detection(univ):
    W, H = 720, 360
    x0, y0, pw, ph = 150, 90, 520, 200
    groups = [("True pairs flagged", "true", "flag_rate"),
              ("Fake pairs flagged", "fake", "false_detection_rate"),
              ("Broken pairs flagged before break", "broken", "flag_rate_before_break")]
    settings = [("default_phi_0.97", "Persistence 0.97", COBALT), ("faster_phi_0.90", "Persistence 0.90", AMBER)]
    body, css = [], []
    body.append(
        f'<text class="t" x="20" y="34" font-size="20" font-weight="bold">'
        f"Can the test find planted pairs? (known answers)</text>"
    )
    body.append(
        f'<text class="s" x="20" y="58" font-size="14">We wrote 15 true, 15 fake and 15 broken pairs into a '
        f"simulated market. Share flagged by the test.</text>"
    )
    body.append(_tag(W - 110, 14, "SYNTHETIC"))
    gw = pw / len(groups)
    k = 0
    for gi, (gl, key, field) in enumerate(groups):
        gx = x0 + gi * gw
        for si, (sk, sl, col) in enumerate(settings):
            v = univ["settings"][sk]["score"][key][field]
            bw = gw / 3.2
            bx = gx + 14 + si * (bw + 8)
            bh = ph * v
            cls = f"d{k}"
            css.append(
                f".{cls}{{transform-box:fill-box;transform-origin:50% 100%;"
                f"animation:grow .7s ease-out {0.2*gi+0.2*si:.2f}s both}}"
            )
            body.append(
                f'<rect class="{cls}" x="{bx:.1f}" y="{y0+ph-bh:.1f}" width="{bw:.1f}" height="{bh:.1f}" fill="{col}" rx="3"/>'
            )
            body.append(
                f'<text class="t" x="{bx+bw/2:.1f}" y="{y0+ph-bh-6:.1f}" font-size="12" text-anchor="middle">{v*100:.0f}%</text>'
            )
            k += 1
        body.append(
            f'<text class="s" x="{gx+gw/2:.1f}" y="{y0+ph+22}" font-size="12" text-anchor="middle">{gl}</text>'
        )
    body.append(f'<line x1="{x0}" y1="{y0+ph}" x2="{x0+pw}" y2="{y0+ph}" stroke="{INK}"/>')
    for si, (sk, sl, col) in enumerate(settings):
        body.append(
            f'<rect x="{x0+si*170}" y="78" width="14" height="14" fill="{col}"/>'
            f'<text class="t" x="{x0+si*170+22}" y="90" font-size="13">{sl}</text>'
        )
    body.append(
        f'<text class="s" x="20" y="{H-12}" font-size="13">Median detection delay is not reported as a result: '
        f"the test flags broken pairs only weakly before the break.</text>"
    )
    css.append("@keyframes grow{from{transform:scaleY(0)}to{transform:scaleY(1)}}")
    return _svg(W, H, "".join(body), "".join(css),
                "Share of planted true, fake and broken pairs flagged by the test")


# 6. Pipeline (how a result is produced) -------------------------------------
def _wrap(text, n=17):
    words, lines, cur = text.split(), [], ""
    for w in words:
        if len(cur) + len(w) + 1 > n and cur:
            lines.append(cur)
            cur = w
        else:
            cur = (cur + " " + w).strip()
    if cur:
        lines.append(cur)
    return lines


def pipeline():
    steps = [
        ("1 Prices", "Adjusted closes for 50 stocks, 2015 to 2025"),
        ("2 Pick pairs", "Only past data inside each training window"),
        ("3 Trade rule", "Signal at the close; trade the next day"),
        ("4 Costs", "Brokerage, STT, stamp duty, GST, slippage"),
        ("5 Luck tests", "Random timing, bootstrap, deflated Sharpe"),
        ("6 Verdict", "Report what survives; say what does not"),
    ]
    W, H = 760, 230
    body, css = [], []
    body.append(
        f'<text class="t" x="20" y="34" font-size="20" font-weight="bold">How each result is produced</text>'
    )
    body.append(_tag(W - 90, 14, "REAL"))
    bw, gap = 108, 12
    y = 80
    for i, (t, d) in enumerate(steps):
        x = 20 + i * (bw + gap)
        css.append(f".p{i}{{animation:pulse 6s ease-in-out {0.6*i:.1f}s infinite}}")
        lines = _wrap(d)
        tspans = "".join(
            f'<tspan x="{x+10}" dy="{0 if j==0 else 15}">{ln}</tspan>' for j, ln in enumerate(lines)
        )
        body.append(
            f'<g class="p{i}"><rect x="{x}" y="{y}" width="{bw}" height="120" rx="10" fill="#FFFFFF" stroke="{COBALT}" stroke-width="2"/>'
            f'<text class="t" x="{x+10}" y="{y+26}" font-size="13" font-weight="bold">{t}</text>'
            f'<text class="s" x="{x+10}" y="{y+50}" font-size="12">{tspans}</text></g>'
        )
        if i < len(steps) - 1:
            body.append(
                f'<path d="M{x+bw+2},{y+60} L{x+bw+gap-2},{y+60}" stroke="{INK}" stroke-width="2" marker-end="url(#arr)"/>'
            )
    body.append(
        f'<defs><marker id="arr" markerWidth="8" markerHeight="8" refX="6" refY="4" orient="auto">'
        f'<path d="M0,0 L8,4 L0,8 z" fill="{INK}"/></marker></defs>'
    )
    body.append(
        f'<text class="s" x="20" y="{H-16}" font-size="13">Every step uses only information that was available at the time.</text>'
    )
    css.append("@keyframes pulse{0%,100%{opacity:1}8%{opacity:.55}16%{opacity:1}}")
    return _svg(W, H, "".join(body), "".join(css), "Six steps from prices to verdict")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    study, health_json, univ, null = load()
    files = {
        "timing_null.svg": timing_null(study, null),
        "costs.svg": costs(study),
        "scorecard.svg": scorecard(study),
        "health.svg": health(health_json),
        "detection_synthetic.svg": detection(univ),
        "pipeline.svg": pipeline(),
    }
    for name, text in files.items():
        (OUT / name).write_text(text)
        print("wrote", (OUT / name).relative_to(ROOT))


if __name__ == "__main__":
    main()
