"""Browser check for the shared chart tools on every site page that has a chart.

For each page: the toolbar exists for every SVG chart; zoom in changes the viewBox;
Reset restores it; Save PNG downloads a non-empty PNG; no page or console errors.
Writes results/chart_tools_check.json and exits non-zero on any failure.
"""

from __future__ import annotations

import http.server
import json
import socketserver
import tempfile
import threading
from functools import partial
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
PORT = 8766


def serve():
    handler = partial(http.server.SimpleHTTPRequestHandler, directory=str(ROOT / "public"))
    handler.log_message = lambda *a, **k: None
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def check_page(browser, page_path: Path, dl_dir: Path) -> dict:
    page = browser.new_page(accept_downloads=True, viewport={"width": 1000, "height": 900})
    errors: list[str] = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.goto(f"http://127.0.0.1:{PORT}/{page_path.name}", wait_until="load", timeout=60000)
    bars = page.locator(".ct-bar").count()
    svgs = page.evaluate("() => Array.from(document.querySelectorAll('svg')).filter(s => !s.closest('#view3d') && s.getAttribute('viewBox')).length")
    zoom_ok = reset_ok = False
    png_bytes = 0
    if bars:
        first = page.locator("svg:not(#view3d svg)").first
        base = page.evaluate("() => document.querySelector('svg[data-ct-done]').getAttribute('viewBox')")
        page.locator(".ct-bar").first.get_by_role("button", name="Zoom in").click()
        zoomed = page.evaluate("() => document.querySelector('svg[data-ct-done]').getAttribute('viewBox')")
        zoom_ok = zoomed != base
        page.locator(".ct-bar").first.get_by_role("button", name="Reset zoom").click()
        reset_ok = page.evaluate("() => document.querySelector('svg[data-ct-done]').getAttribute('viewBox')") == base
        with page.expect_download(timeout=30000) as dl:
            page.locator(".ct-bar").first.get_by_role("button", name="Save this chart as a PNG").click()
        d = dl.value
        out = dl_dir / d.suggested_filename
        d.save_as(str(out))
        png_bytes = out.stat().st_size
        assert first is not None
    page.close()
    return {
        "page": page_path.name,
        "svg_charts": svgs,
        "toolbars": bars,
        "zoom_changes_view": zoom_ok,
        "reset_restores_view": reset_ok,
        "png_bytes": png_bytes,
        "errors": errors,
    }


def main() -> None:
    pages = sorted(p for p in (ROOT / "site").glob("*.html") if "chart_tools.js" in p.read_text(encoding="utf-8"))
    httpd = serve()
    results = []
    try:
        with sync_playwright() as p, tempfile.TemporaryDirectory() as tmp:
            browser = p.chromium.launch(args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
            for path in pages:
                results.append(check_page(browser, path, Path(tmp)))
            browser.close()
    finally:
        httpd.shutdown()
    failed = [
        r["page"] for r in results
        if r["toolbars"] != r["svg_charts"] or not r["zoom_changes_view"] or not r["reset_restores_view"]
        or r["png_bytes"] <= 0 or r["errors"]
    ]
    out = {"pages": results, "failed": failed, "label": "tool check only; chart values not checked"}
    (ROOT / "results" / "chart_tools_check.json").write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=2))
    if failed:
        raise SystemExit(f"chart tools failed on: {failed}")


if __name__ == "__main__":
    main()
