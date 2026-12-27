// C-style exports for the order book, compiled to WASM (reactor model).
// Label: the engine is the same correctness baseline as src/book.cpp. Not optimised.
#include "book.hpp"

#include <cstdint>
#include <vector>

namespace {
engine::Book g_book;
std::vector<engine::Fill> g_last;
}  // namespace

extern "C" {

void book_reset() {
    g_book = engine::Book();
    g_last.clear();
}

// Returns the number of fills; the fills are kept for book_fill_* accessors.
int32_t book_add(uint64_t id, int32_t side, int64_t price, int64_t qty) {
    g_last = g_book.add_limit(id, side == 0 ? engine::Side::Buy : engine::Side::Sell, price, qty);
    return static_cast<int32_t>(g_last.size());
}

int32_t book_cancel(uint64_t id) { return g_book.cancel(id) ? 1 : 0; }

int32_t book_has_bid() { return g_book.has_bid() ? 1 : 0; }
int32_t book_has_ask() { return g_book.has_ask() ? 1 : 0; }
int64_t book_best_bid() { return g_book.has_bid() ? g_book.best_bid() : 0; }
int64_t book_best_ask() { return g_book.has_ask() ? g_book.best_ask() : 0; }
int64_t book_qty_at(int32_t side, int64_t price) {
    return g_book.qty_at(side == 0 ? engine::Side::Buy : engine::Side::Sell, price);
}

int32_t book_resting() { return static_cast<int32_t>(g_book.resting_orders()); }

int64_t book_fill_price(int32_t i) { return g_last[static_cast<size_t>(i)].price; }
int64_t book_fill_qty(int32_t i) { return g_last[static_cast<size_t>(i)].qty; }
uint64_t book_fill_maker(int32_t i) { return g_last[static_cast<size_t>(i)].maker_id; }

}  // extern "C"
