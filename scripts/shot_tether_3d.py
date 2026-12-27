"""Screenshot site/tether_3d.html in headless Chromium using SwiftShader (software WebGL).

Writes docs/visual/tether_3d_desktop.png and results/tether_3d_check.json (console
errors, status text, whether the 3D view reported ready). Fails if the 3D view does
not become ready or the page logs an error.
"""

from __future__ import annotations

import http.server
import json
import socketserver
import threading
from functools import partial
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
PORT = 8765


def serve():
    handler = partial(http.server.SimpleHTTPRequestHandler, directory=str(ROOT))
    handler.log_message = lambda *a, **k: None
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def main() -> None:
    httpd = serve()
    errors: list[str] = []
    result: dict = {}
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]
            )
            page = browser.new_page(viewport={"width": 1000, "height": 900})
            page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(f"http://127.0.0.1:{PORT}/site/tether_3d.html", wait_until="load", timeout=60000)
            # The view also starts itself when the section scrolls into view; click only if still idle.
            if page.is_enabled("#load3d"):
                page.click("#load3d", timeout=10000)
            ready = False
            try:
                page.wait_for_function("window.__tether3dReady === true", timeout=120000)
                ready = True
            except Exception:
                ready = False
            page.wait_for_timeout(1500)
            status = page.inner_text("#status3d")
            gl = page.evaluate(
                "() => { const c = document.createElement('canvas'); const g = c.getContext('webgl2'); "
                "if (!g) return 'none'; const d = g.getExtension('WEBGL_debug_renderer_info'); "
                "return d ? g.getParameter(d.UNMASKED_RENDERER_WEBGL) : 'unknown'; }"
            )
            view = page.locator("#view3d")
            view.scroll_into_view_if_needed()
            out = ROOT / "docs" / "visual" / "tether_3d_desktop.png"
            out.parent.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(out), full_page=True, animations="disabled", timeout=60000)
            browser.close()
    finally:
        httpd.shutdown()
    result = {
        "page": "site/tether_3d.html",
        "label": "SYNTHETIC",
        "renderer": gl,
        "three_ready": ready,
        "status_text": status,
        "console_errors": errors,
        "screenshot": "docs/visual/tether_3d_desktop.png",
    }
    (ROOT / "results" / "tether_3d_check.json").write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))
    if not ready or errors:
        raise SystemExit("3D check failed: see results/tether_3d_check.json")


if __name__ == "__main__":
    main()
