"""Build site/luck_machine_3d.html from results/luck_machine.json (REAL, development period only).

This is a SUMMARY view: the results file keeps six rows (observed Sharpe, null mean, p) and
not the 5,000 null samples per method. So the 3D shows bars for the observed value and a
flat marker at the null mean. It is not a null distribution and does not correct for the
15 logged trials. The 3D library (three.js 0.160.0, pinned) loads only on request; the 2D
SVG is the fallback and is always present.
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
THREE_VERSION = "0.160.0"
CDN = f"https://cdn.jsdelivr.net/npm/three@{THREE_VERSION}"
COBALT, AMBER, INK, PAPER, GREY = "#4C6FFF", "#FFB020", "#0A1128", "#F5F7FB", "#8A93A6"
NAMES = {"distance": "Distance", "engle_granger": "Engle-Granger", "kalman": "Kalman",
         "ou_bertram": "OU bands", "copula": "Copula", "pca": "PCA"}


def load_rows() -> list[dict]:
    data = json.loads((ROOT / "results" / "luck_machine.json").read_text())
    assert data["label"] == "REAL", "expected REAL results"
    return [{"method": r["method"], "name": NAMES[r["method"]], "observed": float(r["observed"]),
             "null_mean": float(r["null_mean"]), "p": float(r["p"]), "n": int(r["n"])} for r in data["rows"]]


def svg_fallback(rows: list[dict]) -> str:
    W, H, L, R, T, B = 760, 340, 60, 20, 24, 290
    lo = min(min(r["observed"], r["null_mean"]) for r in rows) - 0.1
    hi = max(max(r["observed"], r["null_mean"]) for r in rows) + 0.1
    def y(v: float) -> float:
        return T + (hi - v) / (hi - lo) * (B - T)
    slot = (W - L - R) / len(rows)
    out = [f'<svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="Observed Sharpe against the null mean, per method">']
    for v in (-0.5, 0, 0.5):
        out.append(f'<line x1="{L}" y1="{y(v):.1f}" x2="{W - R}" y2="{y(v):.1f}" stroke="#D8DEEA"/>')
        out.append(f'<text x="{L - 6}" y="{y(v) + 4:.1f}" font-size="12" text-anchor="end" fill="{INK}">{v:+.1f}</text>')
    for i, r in enumerate(rows):
        cx = L + slot * (i + 0.5)
        colour = COBALT if r["p"] < 0.05 else GREY
        top, bot = y(max(r["observed"], 0)), y(min(r["observed"], 0))
        out.append(f'<rect x="{cx - 18:.1f}" y="{top:.1f}" width="36" height="{max(1, bot - top):.1f}" fill="{colour}">'
                   f'<title>{r["name"]}: observed Sharpe {r["observed"]:+.3f}, p {r["p"]:.3f}</title></rect>')
        out.append(f'<line x1="{cx - 26:.1f}" y1="{y(r["null_mean"]):.1f}" x2="{cx + 26:.1f}" y2="{y(r["null_mean"]):.1f}" stroke="{AMBER}" stroke-width="3">'
                   f'<title>{r["name"]}: null mean {r["null_mean"]:+.3f}</title></line>')
        out.append(f'<text x="{cx:.1f}" y="{B + 18}" font-size="12" text-anchor="middle" fill="{INK}">{r["name"]}</text>')
        out.append(f'<text x="{cx:.1f}" y="{B + 34}" font-size="11" text-anchor="middle" fill="#4A5573">p {r["p"]:.2f}</text>')
    out.append("</svg>")
    return "\n".join(out)


JS = r"""
const THREE_MODULE = __CDN__ + "/build/three.module.js";
const CONTROLS_MODULE = __CDN__ + "/examples/jsm/controls/OrbitControls.js";
const ROWS = __ROWS__;

function webglAvailable() {
  try { const c = document.createElement("canvas"); return !!(c.getContext("webgl2") || c.getContext("webgl")); }
  catch (e) { return false; }
}

async function start3D(mount, status) {
  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (!webglAvailable()) { status("WebGL is not available here. The 2D chart above shows the same numbers."); return; }
  let THREE, OrbitControls;
  try {
    THREE = await import(THREE_MODULE);
    ({ OrbitControls } = await import(CONTROLS_MODULE));
  } catch (e) { status("The 3D library could not be loaded. The 2D chart above shows the same numbers."); return; }
  const w = mount.clientWidth, h = Math.max(320, Math.round(w * 0.55));
  mount.style.height = h + "px";
  const renderer = new THREE.WebGLRenderer({ antialias: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  renderer.setSize(w, h);
  mount.appendChild(renderer.domElement);
  const scene = new THREE.Scene();
  scene.background = new THREE.Color("#F5F7FB");
  const camera = new THREE.PerspectiveCamera(45, w / h, 0.1, 100);
  camera.position.set(0, 4, 11);
  const controls = new OrbitControls(camera, renderer.domElement);
  controls.target.set(0, 0, 0);
  controls.enableDamping = true;
  controls.autoRotate = !reduced;
  controls.autoRotateSpeed = 0.5;
  scene.add(new THREE.AmbientLight("#ffffff", 0.85));
  const key = new THREE.DirectionalLight("#ffffff", 0.8);
  key.position.set(4, 8, 6);
  scene.add(key);
  scene.add(new THREE.GridHelper(14, 14, "#4C6FFF", "#D6DCEB"));
  const bars = [];
  const scale = 4;
  ROWS.forEach((r, i) => {
    const x = (i - (ROWS.length - 1) / 2) * 1.5;
    const height = Math.max(0.05, Math.abs(r.observed) * scale);
    const colour = r.p < 0.05 ? "#4C6FFF" : "#8A93A6";
    const mat = new THREE.MeshStandardMaterial({ color: colour, roughness: 0.45 });
    const bar = new THREE.Mesh(new THREE.BoxGeometry(0.8, height, 0.8), mat);
    bar.position.set(x, (r.observed >= 0 ? 1 : -1) * height / 2, 0);
    bar.userData.target = bar.position.y;
    bar.userData.start = 0;
    scene.add(bar);
    bars.push(bar);
    const marker = new THREE.Mesh(new THREE.BoxGeometry(1.4, 0.06, 1.4),
      new THREE.MeshStandardMaterial({ color: "#FFB020", transparent: true, opacity: 0.85 }));
    marker.position.set(x, r.null_mean * scale, 0);
    scene.add(marker);
  });
  const started = performance.now();
  let frames = 0;
  renderer.setAnimationLoop((now) => {
    const t = reduced ? 1 : Math.min(1, (now - started) / 900);
    const ease = 1 - Math.pow(1 - t, 3);
    bars.forEach((b) => { b.position.y = b.userData.target * ease; });
    controls.update();
    renderer.render(scene, camera);
    frames += 1;
    if (frames === 3) window.__luck3dReady = true;
  });
  window.addEventListener("resize", () => {
    const nw = mount.clientWidth;
    renderer.setSize(nw, h);
    camera.aspect = nw / h;
    camera.updateProjectionMatrix();
  });
  document.getElementById("load3d").textContent = "3D view on";
  status("3D view running. Drag to orbit. Bars: observed Sharpe. Amber plates: null mean. Summary only, not a null distribution.");
}

(function init() {
  const mount = document.getElementById("view3d");
  const btn = document.getElementById("load3d");
  const status = (msg) => { document.getElementById("status3d").textContent = msg; };
  let started = false;
  const go = () => {
    if (started) return; started = true; btn.disabled = true; btn.textContent = "3D view loading";
    start3D(mount, status).catch(() => status("The 3D view could not start. The 2D chart above shows the same numbers."));
  };
  btn.addEventListener("click", go);
  if ("IntersectionObserver" in window) {
    const io = new IntersectionObserver((entries) => {
      if (entries.some((e) => e.isIntersecting)) { io.disconnect(); go(); }
    }, { rootMargin: "200px" });
    io.observe(mount);
  }
})();
"""


def build_html(rows: list[dict]) -> str:
    js = (JS.replace("__CDN__", json.dumps(CDN)).replace("__ROWS__", json.dumps(rows)))
    takeaway = ("Only distance has an observed Sharpe above its null mean with p below 0.05 (p = 0.032), "
                "and that is before any correction for the 15 logged trials. OU bands is above its null mean with p 0.27. "
                "The other four methods are below their null means.")
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>TETHER: Luck Machine (3D summary)</title><style>
body{{margin:0;background:{PAPER};color:{INK};font-family:'IBM Plex Sans',Helvetica,Arial,sans-serif;line-height:1.5}}
main{{max-width:880px;margin:0 auto;padding:28px 20px 60px}}
h1{{font-family:'Space Grotesk',Helvetica,Arial,sans-serif;font-size:30px;margin:0 0 6px}}
h2{{font-family:'Space Grotesk',Helvetica,Arial,sans-serif;font-size:21px;margin:30px 0 6px}}
.tag{{display:inline-block;background:#4C6FFF;color:#fff;border-radius:12px;padding:2px 10px;font-size:12px;font-weight:700;letter-spacing:.06em;margin-right:6px}}
.tag.warn{{background:#FFB020;color:{INK}}}
.card{{background:#fff;border-radius:12px;padding:18px 20px;margin:12px 0;box-shadow:0 1px 2px rgba(10,17,40,.06)}}
.src{{font-size:13px;color:#4A5573}} .src a{{color:#4C6FFF}}
.take{{font-size:16px;margin:8px 0 0}}
button{{font:600 15px 'IBM Plex Sans',Helvetica,Arial,sans-serif;background:#4C6FFF;color:#fff;border:0;border-radius:8px;padding:10px 16px;cursor:pointer}}
button:disabled{{background:#9AA3B8}}
button:focus-visible,a:focus-visible{{outline:3px solid #FFB020;outline-offset:2px}}
#view3d{{width:100%;border-radius:8px;overflow:hidden}}
#status3d{{font-size:13px;color:#4A5573;min-height:1.4em}}
</style></head>
<body><main>
<span class="tag">REAL · development period only</span><span class="tag warn">Summary, not a distribution</span>
<h1>Luck Machine (3D summary)</h1>
<p>How well each method's observed Sharpe beats what luck alone would give. The results file keeps one summary row per method (observed value, null mean, p-value), not the full null samples, so this view shows those six numbers only.</p>

<h2>1. Observed against the null mean</h2>
<div class="card">
{svg_fallback(rows)}
<p class="take">{takeaway}</p>
<p class="src">Source: <a href="../results/luck_machine.json">results/luck_machine.json</a> (REAL, 5,000 null draws per method, development period only). Built by scripts/build_luck_machine_3d.py. Hover a bar for its values.</p>
</div>

<h2>2. Orbit the 3D summary</h2>
<div class="card">
<p>Loads only when you ask or scroll here. three.js {THREE_VERSION} is pinned. If WebGL or the library is missing, the chart above is the fallback. Bars are the observed Sharpe; amber plates are the null mean. Blue bars have p below 0.05; grey do not.</p>
<button id="load3d" type="button">Load 3D view</button>
<div id="view3d"></div>
<p id="status3d" role="status"></p>
</div>
<script type="importmap">{{"imports":{{"three":"{CDN}/build/three.module.js"}}}}</script>
<script type="module">{js}</script>
</main></body></html>
"""


def main() -> None:
    rows = load_rows()
    out = ROOT / "site" / "luck_machine_3d.html"
    out.write_text(build_html(rows), encoding="utf-8")
    print(f"wrote {out} ({len(rows)} methods)")


if __name__ == "__main__":
    main()
