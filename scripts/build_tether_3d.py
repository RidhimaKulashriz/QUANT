"""Build site/tether_3d.html from results/tether_constellation.json (SYNTHETIC).

The 3D view loads three.js 0.160.0 from a pinned CDN URL only when the user asks
for it (or the section scrolls into view). The 2D SVG is always in the page and is
the fallback when WebGL is missing or the 3D code fails to load.
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
THREE_VERSION = "0.160.0"
CDN = f"https://cdn.jsdelivr.net/npm/three@{THREE_VERSION}"
COLOURS = {"true": "#4C6FFF", "broken": "#FF4D4D", "fake": "#FFB020"}
LABELS = {"true": "Still linked (true)", "broken": "Planted break (broken)", "fake": "Never linked (fake)"}
LANE_X = {"true": 0, "broken": 1, "fake": 2}


def load_points() -> list[dict]:
    data = json.loads((ROOT / "results" / "tether_constellation.json").read_text())
    pts = []
    for p in data["points"]:
        pts.append({"pair": p["pair"], "kind": p["kind"], "flag": float(p["flag_share"])})
    return pts


def kind_means(pts: list[dict]) -> dict[str, float]:
    out = {}
    for k in LANE_X:
        vals = [p["flag"] for p in pts if p["kind"] == k]
        out[k] = sum(vals) / len(vals)
    return out


def svg_fallback(pts: list[dict]) -> str:
    W, H, L, B, T = 640, 320, 70, 280, 24
    def x_of(kind: str, i: int, n: int) -> float:
        lane = LANE_X[kind] * (W - 2 * L) / 2 + L
        return lane + (i - (n - 1) / 2) * 9
    def y_of(v: float) -> float:
        return B - v * (B - T)
    parts = [f'<svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="Flag share of each synthetic pair, by kind">']
    for v in (0, 0.5, 1):
        y = y_of(v)
        parts.append(f'<line x1="{L}" y1="{y:.1f}" x2="{W - L}" y2="{y:.1f}" stroke="#E3E8F3"/>')
        parts.append(f'<text x="{L - 8}" y="{y + 4:.1f}" font-size="12" text-anchor="end" fill="#4A5573">{v:.1f}</text>')
    for kind, lane in LANE_X.items():
        cx = lane * (W - 2 * L) / 2 + L
        parts.append(f'<text x="{cx:.1f}" y="{B + 22}" font-size="13" text-anchor="middle" fill="#0A1128">{LABELS[kind]}</text>')
        group = [p for p in pts if p["kind"] == kind]
        for i, p in enumerate(group):
            parts.append(
                f'<circle cx="{x_of(kind, i, len(group)):.1f}" cy="{y_of(p["flag"]):.1f}" r="5" '
                f'fill="{COLOURS[kind]}" opacity="0.9"><title>{p["pair"]}: flagged {p["flag"]:.3f} of evaluations</title></circle>'
            )
    parts.append(f'<text x="{L - 8}" y="{T - 12}" font-size="12" text-anchor="end" fill="#4A5573">flag share ↑</text>')
    parts.append("</svg>")
    return "\n".join(parts)


JS = r"""
const THREE_MODULE = __CDN__ + "/build/three.module.js";
const CONTROLS_MODULE = __CDN__ + "/examples/jsm/controls/OrbitControls.js";
const POINTS = __POINTS__;
const LANE_X = __LANE_X__;
const COLOURS = __COLOURS__;

function webglAvailable() {
  try {
    const c = document.createElement("canvas");
    return !!(c.getContext("webgl2") || c.getContext("webgl"));
  } catch (e) { return false; }
}

async function start3D(mount, status) {
  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (!webglAvailable()) { status("WebGL is not available here. The 2D view above shows the same data."); return; }
  let THREE, OrbitControls;
  try {
    THREE = await import(THREE_MODULE);
    ({ OrbitControls } = await import(CONTROLS_MODULE));
  } catch (e) {
    status("The 3D library could not be loaded. The 2D view above shows the same data.");
    return;
  }
  const w = mount.clientWidth, h = Math.max(320, Math.round(w * 0.55));
  mount.style.height = h + "px";
  const renderer = new THREE.WebGLRenderer({ antialias: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  renderer.setSize(w, h);
  mount.appendChild(renderer.domElement);
  const scene = new THREE.Scene();
  scene.background = new THREE.Color("#F5F7FB");
  const camera = new THREE.PerspectiveCamera(45, w / h, 0.1, 100);
  camera.position.set(0, 7, 12);
  const controls = new OrbitControls(camera, renderer.domElement);
  controls.target.set(0, 2, 0);
  controls.enableDamping = true;
  controls.autoRotate = !reduced;
  controls.autoRotateSpeed = 0.6;
  scene.add(new THREE.AmbientLight("#ffffff", 0.8));
  const key = new THREE.DirectionalLight("#ffffff", 0.9);
  key.position.set(4, 10, 6);
  scene.add(key);
  const grid = new THREE.GridHelper(14, 14, "#4C6FFF", "#D6DCEB");
  grid.position.y = 0;
  scene.add(grid);

  const counts = {};
  const spheres = [];
  const sphereGeo = new THREE.SphereGeometry(0.22, 24, 16);
  POINTS.forEach((p) => {
    const i = counts[p.kind] = (counts[p.kind] || 0);
    counts[p.kind] = i + 1;
    const x = (LANE_X[p.kind] - 1) * 4 + (i - 7) * 0.12;
    const z = (i - 7) * 0.5;
    const top = Math.max(0.05, p.flag * 8);
    const mat = new THREE.MeshStandardMaterial({ color: COLOURS[p.kind], roughness: 0.4 });
    const mesh = new THREE.Mesh(sphereGeo, mat);
    mesh.position.set(x, reduced ? top : 0, z);
    mesh.userData = { top, rise: !reduced };
    scene.add(mesh);
    spheres.push(mesh);
    const ropeGeo = new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(x, 0, z), new THREE.Vector3(x, top, z)]);
    const rope = new THREE.Line(ropeGeo, new THREE.LineBasicMaterial({ color: COLOURS[p.kind], transparent: true, opacity: 0.6 }));
    rope.userData = { top, rise: !reduced, x, z };
    scene.add(rope);
    mesh.userData.rope = rope;
  });

  const started = performance.now();
  let frames = 0;
  renderer.setAnimationLoop((now) => {
    const t = Math.min(1, (now - started) / 900);
    const ease = 1 - Math.pow(1 - t, 3);
    spheres.forEach((m) => {
      if (m.userData.rise) m.position.y = m.userData.top * ease;
      const r = m.userData.rope;
      if (r.userData.rise) r.scale.y = Math.max(0.001, ease);
    });
    controls.update();
    renderer.render(scene, camera);
    frames += 1;
    if (frames === 3) window.__tether3dReady = true;
  });

  window.addEventListener("resize", () => {
    const nw = mount.clientWidth;
    renderer.setSize(nw, h);
    camera.aspect = nw / h;
    camera.updateProjectionMatrix();
  });
  document.getElementById("load3d").textContent = "3D view on";
  status("3D view running. Drag to orbit; scroll to zoom. Height is the share of evaluations flagged.");
}

(function init() {
  const mount = document.getElementById("view3d");
  const btn = document.getElementById("load3d");
  const status = (msg) => { document.getElementById("status3d").textContent = msg; };
  let started = false;
  const go = () => { if (started) return; started = true; btn.disabled = true; btn.textContent = "3D view loading"; start3D(mount, status).catch(() => status("The 3D view could not start. The 2D view above shows the same data.")); };
  btn.addEventListener("click", go);
  if ("IntersectionObserver" in window) {
    const io = new IntersectionObserver((entries) => {
      if (entries.some((e) => e.isIntersecting)) { io.disconnect(); go(); }
    }, { rootMargin: "200px" });
    io.observe(mount);
  }
})();
"""


def build_html(pts: list[dict]) -> str:
    means = kind_means(pts)
    js = (
        JS.replace("__CDN__", json.dumps(CDN))
        .replace("__POINTS__", json.dumps(pts))
        .replace("__LANE_X__", json.dumps(LANE_X))
        .replace("__COLOURS__", json.dumps(COLOURS))
    )
    takeaway = (
        f"Average flag share: still-linked pairs {means['true']:.3f}, planted breaks {means['broken']:.3f}, "
        f"never-linked pairs {means['fake']:.3f}. "
        "Linked pairs are flagged about twice as often as planted breaks, and breaks look like never-linked pairs. "
        "So the flag does not separate breaks from fakes, and it is not a break probability."
    )
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>TETHER: Tether (3D)</title><style>
body{{margin:0;background:#F5F7FB;color:#0A1128;font-family:'IBM Plex Sans',Helvetica,Arial,sans-serif;line-height:1.5}}
main{{max-width:880px;margin:0 auto;padding:28px 20px 60px}}
h1{{font-family:'Space Grotesk',Helvetica,Arial,sans-serif;font-size:30px;margin:0 0 6px}}
h2{{font-family:'Space Grotesk',Helvetica,Arial,sans-serif;font-size:21px;margin:30px 0 6px}}
.tag{{display:inline-block;background:#FFB020;color:#0A1128;border-radius:12px;padding:2px 10px;font-size:12px;font-weight:700;letter-spacing:.06em}}
.card{{background:#fff;border-radius:12px;padding:18px 20px;margin:12px 0;box-shadow:0 1px 2px rgba(10,17,40,.06)}}
.src{{font-size:13px;color:#4A5573}} .src a{{color:#4C6FFF}}
.take{{font-size:16px;margin:8px 0 0}}
button{{font:600 15px 'IBM Plex Sans',Helvetica,Arial,sans-serif;background:#4C6FFF;color:#fff;border:0;border-radius:8px;padding:10px 16px;cursor:pointer}}
button:disabled{{background:#9AA3B8}}
button:focus-visible,a:focus-visible{{outline:3px solid #FFB020;outline-offset:2px}}
.legend{{font-size:14px;margin:8px 0;display:flex;gap:16px;flex-wrap:wrap}}
.sw{{display:inline-block;width:12px;height:12px;border-radius:50%;margin-right:6px;vertical-align:middle}}
#view3d{{width:100%;border-radius:8px;overflow:hidden;min-height:0}}
#status3d{{font-size:13px;color:#4A5573;min-height:1.4em}}
</style></head>
<body><main>
<span class="tag">SYNTHETIC · planted pairs with known answers</span>
<h1>Tether (3D)</h1>
<p>Forty-five synthetic pairs: 15 that stay linked, 15 with a planted break, and 15 that were never linked. Each pair is a sphere on a rope. Its height is the share of evaluation dates on which the plain test flagged it.</p>

<h2>1. The same data, in 2D</h2>
<div class="card">
<div class="legend">
<span><span class="sw" style="background:{COLOURS['true']}"></span>{LABELS['true']}</span>
<span><span class="sw" style="background:{COLOURS['broken']}"></span>{LABELS['broken']}</span>
<span><span class="sw" style="background:{COLOURS['fake']}"></span>{LABELS['fake']}</span>
</div>
{svg_fallback(pts)}
<p class="take">{takeaway}</p>
<p class="src">Source: <a href="../results/tether_constellation.json">results/tether_constellation.json</a> (SYNTHETIC). Built by scripts/build_tether_3d.py. Hover a dot for its pair name.</p>
</div>

<h2>2. Orbit the 3D view</h2>
<div class="card">
<p>The 3D view loads only when you ask for it or scroll here. It uses three.js {THREE_VERSION} from a pinned CDN address. If WebGL or the library is missing, the 2D view above is the fallback.</p>
<button id="load3d" type="button">Load 3D view</button>
<div id="view3d"></div>
<p id="status3d" role="status"></p>
<p class="src">Source: the same results file. Pinned: three@{THREE_VERSION}.</p>
</div>
<script type="importmap">{{"imports":{{"three":"{CDN}/build/three.module.js"}}}}</script>
<script type="module">{js}</script>
</main></body></html>
"""


def main() -> None:
    pts = load_points()
    html = build_html(pts)
    out = ROOT / "site" / "tether_3d.html"
    out.write_text(html, encoding="utf-8")
    print(f"wrote {out} ({len(pts)} pairs, {len(html)} bytes)")


if __name__ == "__main__":
    main()
