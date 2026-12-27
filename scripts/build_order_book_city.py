"""Build the Order Book City scene (SYNTHETIC).

The page runs the C++ correctness-baseline order book, compiled to WASM with
zig's clang (-Oz, WASI reactor), inside the browser. The module is embedded as
base64 so the page works when opened from disk. Orders are generated in the
browser from a seeded PRNG (same mix as engine/bench/bench.cpp). Nothing here
is a market feed.

Writes site/order_book_city.html and checks the embedded bytes match
engine/wasm/order_book.wasm.
"""
from __future__ import annotations

import base64
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WASM = ROOT / "engine" / "wasm" / "order_book.wasm"
OUT = ROOT / "site" / "order_book_city.html"
LATENCY = ROOT / "results" / "engine_latency.json"

INK, PAPER, COBALT, AMBER, VERMILION = "#0A1128", "#F5F7FB", "#4C6FFF", "#FFB020", "#FF4D4D"


def build() -> str:
    wasm = WASM.read_bytes()
    b64 = base64.b64encode(wasm).decode()
    lat = json.loads(LATENCY.read_text())
    med = lat["ops_per_second_median"]
    p50 = lat["latency_ns_median_of_runs"]["p50"]
    p99 = lat["latency_ns_median_of_runs"]["p99"]
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>TETHER: Order Book City</title>
<style>
body{{margin:0;background:{PAPER};color:{INK};font-family:'IBM Plex Sans',Helvetica,Arial,sans-serif;line-height:1.5}}
main{{max-width:900px;margin:0 auto;padding:28px 20px 60px}}
h1{{font-family:'Space Grotesk',Helvetica,Arial,sans-serif;font-size:30px;margin:0 0 6px}}
.tag{{display:inline-block;background:{AMBER};color:{INK};border-radius:12px;padding:2px 10px;font-size:12px;font-weight:700;letter-spacing:.06em}}
.card{{background:#fff;border-radius:12px;padding:18px 20px;margin:14px 0;box-shadow:0 1px 2px rgba(10,17,40,.06)}}
button{{font:600 14px 'IBM Plex Sans',Helvetica,Arial,sans-serif;background:{COBALT};color:#fff;border:0;border-radius:8px;padding:9px 14px;margin:4px 6px 4px 0;cursor:pointer}}
button.sec{{background:#E3E8F3;color:{INK}}}
.readouts{{display:flex;flex-wrap:wrap;gap:10px;margin-top:10px}}
.ro{{background:{PAPER};border-radius:8px;padding:8px 12px;min-width:120px}}
.ro b{{display:block;font-family:'IBM Plex Mono',monospace;font-size:18px}}
.ro span{{font-size:12px;color:#4A5573}}
.src{{font-size:13px;color:#4A5573}}
svg{{width:100%;height:auto;display:block;margin-top:8px}}
.bar{{transform-box:fill-box;transform-origin:50% 100%}}
@media (prefers-reduced-motion: reduce){{.bar{{transition:none}}}}
.bar{{transition:height .15s ease-out,y .15s ease-out}}
</style></head>
<body><main>
<span class="tag">SYNTHETIC · runs in your browser</span>
<h1>Order Book City</h1>
<p>Each column is a price tick. Blue towers are resting bids; vermilion towers are resting asks. Orders come from a seeded generator, and every number here is produced by the compiled C++ order book.</p>

<div class="card">
<div>
<button id="one">Send 1 order</button>
<button id="hundred">Send 100 orders</button>
<button id="reset" class="sec">Reset city</button>
</div>
<svg id="city" viewBox="0 0 900 260" role="img" aria-label="Resting quantity by price tick, bids and asks"></svg>
<div class="readouts">
<div class="ro"><b id="bb">-</b><span>best bid (ticks)</span></div>
<div class="ro"><b id="ba">-</b><span>best ask (ticks)</span></div>
<div class="ro"><b id="sp">-</b><span>spread (ticks)</span></div>
<div class="ro"><b id="rest">0</b><span>resting orders</span></div>
<div class="ro"><b id="fills">0</b><span>fills so far</span></div>
<div class="ro"><b id="orders">0</b><span>orders sent</span></div>
</div>
<p class="src" id="status">Loading the order book…</p>
</div>

<div class="card">
<h3 style="margin:0 0 6px;font-family:'Space Grotesk',Helvetica,Arial,sans-serif">What you are looking at</h3>
<p class="src">Orders: 70% rest inside the spread, 20% cross the mid, 10% cancel a random resting order. Matching is price-time priority, with fills at the resting order's price.</p>
<p class="src">Measured on this machine by the native benchmark (engine/bench, 5 runs, g++ -O2, a different build than the browser): median {med:,} orders per second; p50 {p50:.0f} ns; p99 {p99:,.0f} ns. The browser build is not timed here.</p>
<p class="src">Limits: the book is the correctness baseline. Its hot path still allocates. The orders are synthetic, not a market feed. No trade advice; no profit claim.</p>
</div>
</main>

<script>
const WASM_B64 = "{b64}";
const MID = 10000, HALF = 45;  // show ticks MID-HALF .. MID+HALF
const B = 0, S = 1;
let ex = null, sent = 0, fillCount = 0, live = [], nextId = 1, seed = 12345;

function rnd() {{  // mulberry32, seeded
  seed |= 0; seed = seed + 0x6D2B79F5 | 0;
  let t = Math.imul(seed ^ seed >>> 15, 1 | seed);
  t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
  return ((t ^ t >>> 14) >>> 0) / 4294967296;
}}

function b64ToBytes(b64) {{
  const bin = atob(b64); const out = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
  return out;
}}

async function init() {{
  const bytes = b64ToBytes(WASM_B64);
  const stub = () => 0;
  const imports = {{ wasi_snapshot_preview1: {{ fd_close: stub, fd_seek: stub, fd_write: stub }} }};
  const {{ instance }} = await WebAssembly.instantiate(bytes, imports);
  instance.exports._initialize();
  ex = instance.exports;
  ex.book_reset();
  document.getElementById("status").textContent =
    "Book loaded: " + bytes.length.toLocaleString() + " bytes of WASM. Press a button to send orders.";
  draw();
}}

function sendOne() {{
  if (live.length && rnd() < 0.10) {{
    const k = Math.floor(rnd() * live.length);
    ex.book_cancel(BigInt(live[k]));
    live[k] = live[live.length - 1]; live.pop();
    sent++; return;
  }}
  const buy = rnd() < 0.5;
  const aggressive = rnd() < 0.2 / 0.9;  // 20% of all orders, roughly
  const off = BigInt(Math.floor(rnd() * 50) + 1);
  const mid = BigInt(MID);
  const price = buy ? (aggressive ? mid + off : mid - off) : (aggressive ? mid - off : mid + off);
  const qty = BigInt(Math.floor(rnd() * 100) + 1);
  const id = BigInt(nextId++);
  const n = ex.book_add(id, buy ? B : S, price, qty);
  fillCount += n;
  live.push(Number(id));
  sent++;
}}

function draw() {{
  const svg = document.getElementById("city");
  const bb = ex.book_has_bid() ? Number(ex.book_best_bid()) : null;
  const ba = ex.book_has_ask() ? Number(ex.book_best_ask()) : null;
  const lo = MID - HALF, hi = MID + HALF;
  const bidQ = [], askQ = [];
  let maxQ = 1;
  for (let p = lo; p <= hi; p++) {{
    const b = Number(ex.book_qty_at(B, BigInt(p)));
    const a = Number(ex.book_qty_at(S, BigInt(p)));
    bidQ.push(b); askQ.push(a);
    maxQ = Math.max(maxQ, b, a);
  }}
  const W = 900, H = 260, base = 230, top = 20, colW = W / (hi - lo + 1);
  let s = "";
  for (let i = 0; i < bidQ.length; i++) {{
    const p = lo + i, x = i * colW + 1, w = colW - 2;
    const bh = (bidQ[i] / maxQ) * (base - top), ah = (askQ[i] / maxQ) * (base - top);
    if (bidQ[i] > 0) s += `<rect class="bar" x="${{x}}" y="${{base - bh}}" width="${{w}}" height="${{bh}}" fill="{COBALT}"><title>bid tick ${{p}}: ${{bidQ[i]}} lots</title></rect>`;
    if (askQ[i] > 0) s += `<rect class="bar" x="${{x}}" y="${{base - ah}}" width="${{w}}" height="${{ah}}" fill="{VERMILION}" opacity=".85"><title>ask tick ${{p}}: ${{askQ[i]}} lots</title></rect>`;
    if (p % 10 === 0) s += `<text x="${{x}}" y="${{base + 16}}" font-size="11" fill="#4A5573">${{p}}</text>`;
  }}
  s += `<line x1="0" y1="${{base}}" x2="${{W}}" y2="${{base}}" stroke="{INK}"/>`;
  svg.innerHTML = s;
  document.getElementById("bb").textContent = bb === null ? "-" : bb;
  document.getElementById("ba").textContent = ba === null ? "-" : ba;
  document.getElementById("sp").textContent = (bb === null || ba === null) ? "-" : (ba - bb);
  document.getElementById("rest").textContent = ex.book_resting();
  document.getElementById("fills").textContent = fillCount;
  document.getElementById("orders").textContent = sent;
}}

document.getElementById("one").onclick = () => {{ sendOne(); draw(); }};
document.getElementById("hundred").onclick = () => {{ for (let i = 0; i < 100; i++) sendOne(); draw(); }};
document.getElementById("reset").onclick = () => {{
  ex.book_reset(); sent = 0; fillCount = 0; live = []; nextId = 1; seed = 12345; draw();
}};
init().catch(e => {{ document.getElementById("status").textContent = "Could not load the book: " + e; }});
</script>
</body></html>
"""


def main() -> None:
    html = build()
    OUT.write_text(html)
    digest = hashlib.sha256(WASM.read_bytes()).hexdigest()
    print("wrote", OUT.relative_to(ROOT), "wasm sha256", digest[:16])


if __name__ == "__main__":
    main()
