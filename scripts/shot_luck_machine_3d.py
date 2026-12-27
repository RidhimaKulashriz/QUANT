"""Screenshot site/luck_machine_3d.html in headless Chromium (SwiftShader); record the check."""

from __future__ import annotations

import http.server
import json
import socketserver
import threading
from functools import partial
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
PORT = 8767


def main() -> None:
    handler = partial(http.server.SimpleHTTPRequestHandler, directory=str(ROOT))
    handler.log_message = lambda *a, **k: None
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    errors: list[str] = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
            page = browser.new_page(viewport={"width": 1000, "height": 900})
            page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(f"http://127.0.0.1:{PORT}/site/luck_machine_3d.html", wait_until="load", timeout=60000)
            if page.is_enabled("#load3d"):
                page.click("#load3d", timeout=10000)
            try:
                page.wait_for_function("window.__luck3dReady === true", timeout=120000)
                ready = True
            except Exception:
                ready = False
            page.wait_for_timeout(1000)
            status = page.inner_text("#status3d")
            out = ROOT / "docs" / "visual" / "luck_machine_3d_desktop.png"
            out.parent.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(out), full_page=True, animations="disabled", timeout=60000)
            browser.close()
    finally:
        httpd.shutdown()
    result = {"page": "site/luck_machine_3d.html", "label": "REAL (summary only)", "three_ready": ready,
              "status_text": status, "console_errors": errors, "screenshot": "docs/visual/luck_machine_3d_desktop.png"}
    (ROOT / "results" / "luck_machine_3d_check.json").write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))
    if not ready or errors:
        raise SystemExit("luck machine 3D check failed")


if __name__ == "__main__":
    main()
