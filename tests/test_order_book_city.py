"""The Order Book City page embeds exactly the compiled WASM module, and labels itself SYNTHETIC."""
import base64
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_embedded_wasm_matches_built_module():
    html = (ROOT / "site" / "order_book_city.html").read_text()
    m = re.search(r'const WASM_B64 = "([^"]+)"', html)
    assert m, "embedded module not found"
    assert base64.b64decode(m.group(1)) == (ROOT / "engine" / "wasm" / "order_book.wasm").read_bytes()


def test_page_is_labelled_and_has_no_assistant_name():
    page = (ROOT / "site" / "order_book_city.html").read_text().lower()
    assert "synthetic" in page
    for word in ("assistant", "claude", "anthropic", "openai"):
        assert word not in page
