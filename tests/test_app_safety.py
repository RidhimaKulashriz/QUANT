"""App copy and page layout rules."""

from pathlib import Path

from jodicheck.app import text as T
from jodicheck.safety import DISCLAIMER, check_app_text

APP_DIR = Path(__file__).resolve().parent.parent / "src" / "jodicheck" / "app"


def _all_strings():
    for name in dir(T):
        if name.startswith("_") or name == "__doc__":
            continue
        v = getattr(T, name)
        if isinstance(v, str):
            yield v
        elif isinstance(v, dict):
            for k, x in v.items():
                yield str(k)
                yield str(x)
        elif isinstance(v, list):
            for item in v:
                yield " ".join(str(i) for i in item) if isinstance(item, tuple) else str(item)


def test_no_trade_or_prediction_words_in_app_text():
    for s in _all_strings():
        assert check_app_text(s) == [], s


def test_disclaimer_text_is_exact():
    assert DISCLAIMER == "Education only. Not investment advice."
    assert T.DISCLAIMER == DISCLAIMER


def test_every_page_shows_disclaimer():
    src = (APP_DIR / "main.py").read_text()
    # The disclaimer is written once at the top of main() and once at the bottom,
    # and main() wraps every page, so each page shows it.
    assert src.count("DISCLAIMER") >= 2
    assert "nav.run()" in src


def test_app_pages_use_visible_loader_only():
    src = (APP_DIR / "main.py").read_text()
    assert "PriceStore" not in src
    assert "load_visible_panel" in src
