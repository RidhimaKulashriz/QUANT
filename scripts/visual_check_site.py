"""Render site/index.html in headless Chromium at desktop and phone widths.

Writes screenshots to docs/visual/ and prints measured layout problems:
- horizontal overflow (page wider than the viewport)
- text boxes that overlap other text boxes (inside the SVG charts and the body)
Run: python scripts/visual_check_site.py
"""
from __future__ import annotations

import json
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
PAGE = (ROOT / "site" / "index.html").as_uri()
OUT = ROOT / "docs" / "visual"
VIEWPORTS = {"desktop": (1280, 900), "phone": (390, 844)}

OVERLAP_JS = """
() => {
  const boxes = [...document.querySelectorAll('svg text, p, td, th, h1, h2, .tag, .verdict')]
    .map(el => ({el, r: el.getBoundingClientRect(), t: (el.textContent || '').trim().slice(0, 40)}))
    .filter(b => b.r.width > 0 && b.r.height > 0);
  const hits = [];
  for (let i = 0; i < boxes.length; i++) for (let j = i + 1; j < boxes.length; j++) {
    const a = boxes[i], b = boxes[j];
    if (a.el.contains(b.el) || b.el.contains(a.el)) continue;
    const ox = Math.min(a.r.right, b.r.right) - Math.max(a.r.left, b.r.left);
    const oy = Math.min(a.r.bottom, b.r.bottom) - Math.max(a.r.top, b.r.top);
    if (ox > 2 && oy > 2) hits.push([a.t, b.t, Math.round(ox), Math.round(oy)]);
  }
  return {scrollW: document.documentElement.scrollWidth, clientW: document.documentElement.clientWidth, overlaps: hits.slice(0, 20)};
}
"""

results = {}
with sync_playwright() as p:
    browser = p.chromium.launch()
    for name, (w, h) in VIEWPORTS.items():
        page = browser.new_page(viewport={"width": w, "height": h})
        page.goto(PAGE)
        page.wait_for_load_state("load")
        page.screenshot(path=str(OUT / f"tether_{name}.png"), full_page=True)
        results[name] = page.evaluate(OVERLAP_JS)
        page.close()
    browser.close()

(OUT / "layout_report.json").write_text(json.dumps(results, indent=2))
for name, r in results.items():
    print(name, "scrollWidth", r["scrollW"], "clientWidth", r["clientW"],
          "overflow" if r["scrollW"] > r["clientW"] else "no-overflow",
          "overlaps:", len(r["overlaps"]))
    for o in r["overlaps"][:8]:
        print("   ", o)
