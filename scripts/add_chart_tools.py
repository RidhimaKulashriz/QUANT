"""Add the shared chart tools (zoom, keyboard focus, Save PNG) to every site page with a chart.

Idempotent: a page that already loads site/chart_tools.js is left alone.
The tools script and its styles are inserted just before </body>.
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
MARK = "<!-- chart-tools -->"
SNIPPET = (
    MARK
    + '\n<style>.ct-bar{display:flex;gap:6px;align-items:center;margin:4px 0 2px;font:500 13px "IBM Plex Mono",monospace}'
    + ".ct-btn{background:#fff;border:1px solid #0A1128;border-radius:6px;padding:3px 9px;cursor:pointer;font:inherit;color:#0A1128}"
    + ".ct-btn:hover{background:#E8EEFF}.ct-btn:focus-visible,[tabindex]:focus-visible{outline:3px solid #FFB020;outline-offset:2px}"
    + ".ct-zoom-label{min-width:48px;color:#4A5573}</style>\n"
    + '<script src="chart_tools.js" defer></script>\n'
)


def main() -> None:
    changed, skipped = [], []
    for page in sorted(SITE.glob("*.html")):
        text = page.read_text(encoding="utf-8")
        if "<svg" not in text:
            skipped.append(page.name)
            continue
        if MARK in text:
            skipped.append(page.name)
            continue
        if "</body>" not in text:
            raise SystemExit(f"{page.name}: no </body> tag")
        page.write_text(text.replace("</body>", SNIPPET + "</body>", 1), encoding="utf-8")
        changed.append(page.name)
    print("changed:", ", ".join(changed) or "none")
    print("skipped:", ", ".join(skipped) or "none")


if __name__ == "__main__":
    main()
