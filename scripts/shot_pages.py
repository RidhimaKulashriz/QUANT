"""Desktop and phone screenshots of site pages in headless Chromium (SwiftShader).

Usage: python3 scripts/shot_pages.py spectrum order_book_city
Writes docs/visual/<name>_desktop.png and <name>_phone.png. Waits for the page to finish loading,
records console errors in results/page_shots_check.json, and fails on any page error.
"""

from __future__ import annotations

import http.server
import json
import socketserver
import sys
import threading
from functools import partial
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
PORT = 8768


def main(names: list[str]) -> None:
    handler = partial(http.server.SimpleHTTPRequestHandler, directory=str(ROOT / "public"))
    handler.log_message = lambda *a, **k: None
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    results = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
            for name in names:
                for tag, vp in (("desktop", {"width": 1000, "height": 900}), ("phone", {"width": 390, "height": 844})):
                    errors: list[str] = []
                    page = browser.new_page(viewport=vp, device_scale_factor=1)
                    page.on("pageerror", lambda e, errs=errors: errs.append(str(e)))
                    page.on("console", lambda m, errs=errors: errs.append(m.text) if m.type == "error" else None)
                    page.goto(f"http://127.0.0.1:{PORT}/{name}.html", wait_until="load", timeout=60000)
                    page.wait_for_timeout(800)
                    out = ROOT / "docs" / "visual" / f"{name}_{tag}.png"
                    page.screenshot(path=str(out), full_page=True, animations="disabled", timeout=60000)
                    results.append({"page": name, "view": tag, "file": f"docs/visual/{name}_{tag}.png", "errors": errors})
                    page.close()
            browser.close()
    finally:
        httpd.shutdown()
    (ROOT / "results" / "page_shots_check.json").write_text(json.dumps(results, indent=2))
    print(json.dumps(results, indent=2))
    if any(r["errors"] for r in results):
        raise SystemExit("page errors found; see results/page_shots_check.json")


if __name__ == "__main__":
    main(sys.argv[1:] or ["spectrum", "order_book_city"])
