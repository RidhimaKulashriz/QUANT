"""The WASM build of the order book, run under wasmtime.

Expected values are worked out by hand from a short fixed sequence. They do not come
from the code under test.
"""
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
WASM = ROOT / "engine" / "wasm" / "order_book.wasm"
BUY, SELL = 0, 1


@pytest.fixture()
def book():
    wasmtime = pytest.importorskip("wasmtime")
    if not WASM.exists():
        pytest.skip("WASM build not present")
    store = wasmtime.Store()
    wasi = wasmtime.WasiConfig()
    store.set_wasi(wasi)
    module = wasmtime.Module.from_file(store.engine, str(WASM))
    linker = wasmtime.Linker(store.engine)
    linker.define_wasi()
    inst = linker.instantiate(store, module)
    inst.exports(store)["_initialize"](store)
    ex = inst.exports(store)
    ex["book_reset"](store)
    return store, ex


def test_hand_worked_sequence(book):
    store, ex = book
    add = lambda *a: ex["book_add"](store, *a)  # noqa: E731
    assert add(1, SELL, 101, 10) == 0           # rests an ask at 101
    assert ex["book_best_ask"](store) == 101
    assert add(2, BUY, 100, 5) == 0             # rests a bid at 100
    assert ex["book_best_bid"](store) == 100
    assert add(3, BUY, 101, 4) == 1             # crosses ask 1 for 4 at the maker's price 101
    assert ex["book_fill_price"](store, 0) == 101
    assert ex["book_fill_qty"](store, 0) == 4
    assert ex["book_fill_maker"](store, 0) == 1
    assert add(4, BUY, 102, 10) == 1            # takes the remaining 6 at 101, rests 4 at 102
    assert ex["book_fill_qty"](store, 0) == 6
    assert ex["book_best_bid"](store) == 102
    assert ex["book_has_ask"](store) == 0
    assert ex["book_resting"](store) == 2       # ask 1 (10 lots = 4 + 6) and bid 3 are fully filled; bid 2 and bid 4 rest
    assert ex["book_cancel"](store, 4) == 1
    assert ex["book_cancel"](store, 4) == 0     # already gone
    assert ex["book_best_bid"](store) == 100
    assert ex["book_qty_at"](store, BUY, 100) == 5   # bid 2 still has 5 lots
    assert ex["book_qty_at"](store, BUY, 102) == 0   # bid 4 was cancelled


def test_reset_clears_the_book(book):
    store, ex = book
    ex["book_add"](store, 1, SELL, 101, 10)
    ex["book_reset"](store)
    assert ex["book_has_ask"](store) == 0
    assert ex["book_resting"](store) == 0
