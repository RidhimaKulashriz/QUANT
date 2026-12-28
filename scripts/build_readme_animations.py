"""Draw the animated SVGs in docs/visual/anim/ from saved results."""

import csv
import json
import re
from pathlib import Path

OUT = Path("docs/visual/anim")
COL = ["#000000", "#e5484d", "#0070f3", "#12a594", "#f5a623", "#8e4ec6"]


def load(name):
    return json.loads(re.sub(r"\bNaN\b", "null", Path(f"results/{name}.json").read_text()))


def text(x, y, s, size=15, fill="#000", extra=""):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" {extra}>{s}</text>'


def anim(attr, values, dur=6, times="0;0.35;1"):
    return f'<animate attributeName="{attr}" values="{values}" keyTimes="{times}" dur="{dur}s" repeatCount="indefinite"/>'


def save(name, title, body, height=360):
    head = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 {height}" font-family="Segoe UI,Helvetica,Arial,sans-serif">'
    frame = f'<rect width="900" height="{height}" rx="16" fill="#f7f7f7"/>' + text(30, 38, title, 21, extra='font-weight="800"')
    (OUT / f"{name}.svg").write_text(head + frame + body + "</svg>")


def bars(name, title, items, fmt):
    top = max(abs(v) for _, v in items)
    body = ""
    for i, (label, v) in enumerate(items):
        y, w = 62 + i * 44, abs(v) / top * 520
        body += text(30, y + 20, label) + f'<rect x="200" y="{y}" height="28" rx="6" width="{w:.0f}" fill="{"#e5484d" if v < 0 else "#000"}">{anim("width", f"0;{w:.0f};{w:.0f}")}</rect>'
        body += text(210 + w, y + 20, fmt(v))
    save(name, title, body, 80 + len(items) * 44)


def equity():
    rows = list(csv.reader(open("results/dev_returns.csv")))
    curves = []
    for i in range(1, len(rows[0])):
        v, c = 1.0, []
        for r in rows[1:]:
            v *= 1 + float(r[i] or 0)
            c.append(v)
        curves.append(c)
    lo, hi = min(map(min, curves)), max(map(max, curves))
    body = ""
    for i, c in enumerate(curves):
        pts = " ".join(f"{30 + j / (len(c) - 1) * 840:.1f},{320 - (v - lo) / (hi - lo) * 250:.1f}" for j, v in enumerate(c) if j % 4 == 0)
        body += f'<polyline points="{pts}" fill="none" stroke="{COL[i]}" stroke-width="2" pathLength="1" stroke-dasharray="1">{anim("stroke-dashoffset", "1;0;0", 9, "0;0.7;1")}</polyline>'
        body += text(30 + i * 140, 346, rows[0][i + 1].replace("_", " "), 14, COL[i], 'font-weight="700"')
    save("equity", "Six methods, growth of 1 unit (REAL, development period)", body)


def heatmap():
    rows = list(csv.reader(open("results/dev_returns.csv")))
    years = sorted({r[0][:4] for r in rows[1:]})
    body = "".join(text(160 + j * 80, 68, y, 13) for j, y in enumerate(years))
    for i, name in enumerate(rows[0][1:]):
        body += text(30, 100 + i * 40, name.replace("_", " "))
        for j, year in enumerate(years):
            v = 1.0
            for r in rows[1:]:
                if r[0].startswith(year):
                    v *= 1 + float(r[i + 1] or 0)
            pct = (v - 1) * 100
            fill = "#e5484d" if pct < 0 else "#12a594"
            body += f'<rect x="{150 + j * 80}" y="{78 + i * 40}" width="74" height="34" rx="6" fill="{fill}" opacity="{min(abs(pct) / 9, 1) * 0.75 + 0.08:.2f}"/>'
            body += text(168 + j * 80, 100 + i * 40, f"{pct:.1f}", 13)
    body += f'<rect x="150" y="76" width="4" height="240" fill="#000">{anim("x", f"150;{150 + len(years) * 80};150", 8, "0;0.5;1")}</rect>'
    save("heatmap", "Return by year, % (REAL)", body, 340)


def matching():
    body = text(30, 62, "Illustration: a buy order takes the cheapest asks first, oldest first", 14, "#555")
    for i, (price, qty) in enumerate([(103, 14), (102, 9), (101, 8)]):
        y = 90 + i * 44
        body += text(420, y + 21, price) + f'<rect x="470" y="{y}" width="{qty * 16}" height="30" rx="5" fill="#e5484d">'
        if price == 101:
            body += anim("width", "128;128;0;0;128", 7, "0;0.3;0.45;0.9;1")
        if price == 102:
            body += anim("width", "144;144;112;112;144", 7, "0;0.45;0.6;0.9;1")
        body += "</rect>"
    for i, (price, qty) in enumerate([(99, 8), (98, 11), (97, 14)]):
        y = 232 + i * 36
        body += text(420, y + 19, price) + f'<rect x="{400 - qty * 16}" y="{y}" width="{qty * 16}" height="28" rx="5" fill="#12a594"/>'
    body += '<g><rect x="30" y="178" width="190" height="40" rx="8" fill="#000"/>' + text(46, 204, "BUY 10 at 102", 17, "#fff")
    body += '<animateTransform attributeName="transform" type="translate" values="0 0;0 0;440 0;440 0;0 0" keyTimes="0;0.1;0.3;0.9;1" dur="7s" repeatCount="indefinite"/></g>'
    body += f'<g opacity="1">{anim("opacity", "0;0;1;1;0", 7, "0;0.45;0.6;0.9;1")}' + text(540, 270, "Filled 8 at 101, then 2 at 102", 18, extra='font-weight="800"') + "</g>"
    save("matching", "How the order book matches", body)


def zscore():
    ys = [190, 170, 140, 96, 82, 110, 150, 190, 225, 275, 292, 262, 222, 190, 165, 190]
    path = "M" + " L".join(f"{40 + i * 54},{y}" for i, y in enumerate(ys))
    body = text(30, 62, "Illustration: trade when the gap is wide, close when it returns", 14, "#555")
    for y, label in [(100, "sell A, buy B"), (190, "close"), (280, "buy A, sell B")]:
        body += f'<line x1="30" x2="870" y1="{y}" y2="{y}" stroke="#999" stroke-dasharray="6"/>' + text(760, y - 6, label, 13)
    body += f'<path d="{path}" fill="none" stroke="#0070f3" stroke-width="4"/><circle r="10" fill="#000"><animateMotion path="{path}" dur="8s" repeatCount="indefinite"/></circle>'
    save("zscore", "The pair trade", body)


def walkforward():
    body = text(30, 62, "Illustration: fit on the past, test on what comes next, then roll forward", 14, "#555")
    for i in range(5):
        y = 82 + i * 40
        body += f'<g>{anim("opacity", "0;1;1", 7, f"0;{0.1 + i * 0.14:.2f};1")}<rect x="{40 + i * 100}" y="{y}" width="320" height="30" rx="6" fill="#000"/>'
        body += f'<rect x="{364 + i * 100}" y="{y}" width="96" height="30" rx="6" fill="#0070f3"/>' + text(54 + i * 100, y + 20, "fit", 13, "#fff") + text(378 + i * 100, y + 20, "test", 13, "#fff") + "</g>"
    save("walkforward", "No peeking at the future", body, 300)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    study, latency = load("study"), load("engine_latency_fast")["latency_ns_median_of_runs"]
    equity()
    heatmap()
    matching()
    zscore()
    walkforward()
    bars("sharpe", "Sharpe ratio after costs (REAL)", [(k.replace("_", " "), v["sharpe"]) for k, v in study["dev_summary"].items()], lambda v: f"{v:.2f}")
    bars("latency", "Fast book latency (SYNTHETIC workload)", [(k.replace("_", "."), v) for k, v in latency.items()], lambda v: f"{v:.0f} ns")
    bars("hedge", "What one bug did to the best Sharpe", [("before the fix", 0.85), ("after the fix", 0.46)], lambda v: f"{v:.2f}")


if __name__ == "__main__":
    main()
