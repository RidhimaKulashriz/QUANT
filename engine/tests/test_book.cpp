// Unit, property and differential tests for the order book. Label: SYNTHETIC.
// Build with sanitizers: see engine/run_tests.sh
#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <random>
#include <vector>

#include "book.hpp"

using engine::Book;
using engine::Fill;
using engine::Side;

#define CHECK(cond)                                                                 \
    do {                                                                            \
        if (!(cond)) {                                                              \
            std::fprintf(stderr, "FAIL %s:%d: %s\n", __FILE__, __LINE__, #cond);    \
            std::exit(1);                                                           \
        }                                                                           \
    } while (0)

static void test_price_time_priority() {
    Book b;
    CHECK(b.add_limit(1, Side::Sell, 100, 5).empty());
    CHECK(b.add_limit(2, Side::Sell, 100, 5).empty());  // same price, later
    auto f = b.add_limit(3, Side::Buy, 100, 7);
    CHECK(f.size() == 2);
    CHECK(f[0].maker_id == 1 && f[0].qty == 5 && f[0].price == 100);  // earlier order first
    CHECK(f[1].maker_id == 2 && f[1].qty == 2 && f[1].price == 100);
    CHECK(b.resting_orders() == 1);  // order 2 keeps 3 lots
    CHECK(b.best_ask() == 100);
}

static void test_partial_fill_and_rest() {
    Book b;
    b.add_limit(1, Side::Sell, 101, 3);
    auto f = b.add_limit(2, Side::Buy, 101, 10);  // takes 3, rests 7 at 101
    CHECK(f.size() == 1 && f[0].qty == 3);
    CHECK(b.has_bid() && b.best_bid() == 101);
    CHECK(!b.has_ask());
}

static void test_no_cross_rests() {
    Book b;
    b.add_limit(1, Side::Buy, 99, 4);
    b.add_limit(2, Side::Sell, 101, 4);
    CHECK(b.best_bid() == 99 && b.best_ask() == 101);
}

static void test_sweep_levels_at_maker_prices() {
    Book b;
    b.add_limit(1, Side::Sell, 100, 2);
    b.add_limit(2, Side::Sell, 102, 2);
    auto f = b.add_limit(3, Side::Buy, 103, 4);
    CHECK(f.size() == 2);
    CHECK(f[0].price == 100 && f[1].price == 102);  // trades at maker prices
    CHECK(!b.has_ask());
}

static void test_cancel() {
    Book b;
    b.add_limit(1, Side::Buy, 50, 5);
    b.add_limit(2, Side::Buy, 50, 5);
    CHECK(b.cancel(1));
    CHECK(!b.cancel(1));    // already gone
    CHECK(!b.cancel(999));  // never existed
    auto f = b.add_limit(3, Side::Sell, 50, 5);
    CHECK(f.size() == 1 && f[0].maker_id == 2);  // cancelled order was skipped
}

static void test_rejects_bad_input() {
    Book b;
    CHECK(b.add_limit(1, Side::Buy, 10, 0).empty());
    CHECK(b.add_limit(1, Side::Buy, 10, -3).empty());
    CHECK(b.add_limit(7, Side::Buy, 10, 2).empty());
    CHECK(b.add_limit(7, Side::Buy, 9, 2).empty());  // duplicate resting id rejected
    CHECK(b.resting_orders() == 1);
}

// Brute-force reference: a flat list with linear scans. Slow and obviously correct.
struct RefOrder {
    std::uint64_t id;
    Side side;
    std::int64_t price;
    std::int64_t qty;
    std::uint64_t seq;
};

static std::vector<Fill> ref_add(std::vector<RefOrder>& book, std::uint64_t id, Side side, std::int64_t price,
                                 std::int64_t qty, std::uint64_t& seq) {
    std::vector<Fill> fills;
    if (qty <= 0) return fills;
    for (const auto& o : book) if (o.id == id) return fills;
    std::int64_t rem = qty;
    while (rem > 0) {
        int best = -1;
        for (int i = 0; i < static_cast<int>(book.size()); ++i) {
            const auto& o = book[i];
            if (o.side == side) continue;
            if (side == Side::Buy ? o.price > price : o.price < price) continue;
            if (best < 0) { best = i; continue; }
            const auto& b = book[best];
            // best = best price for the taker, then earliest seq
            const bool better_price = side == Side::Buy ? o.price < b.price : o.price > b.price;
            if (better_price || (o.price == b.price && o.seq < b.seq)) best = i;
        }
        if (best < 0) break;
        auto& m = book[best];
        const std::int64_t take = std::min(rem, m.qty);
        fills.push_back(Fill{m.id, id, m.price, take});
        rem -= take;
        m.qty -= take;
        if (m.qty == 0) book.erase(book.begin() + best);
    }
    if (rem > 0) book.push_back(RefOrder{id, side, price, rem, ++seq});
    return fills;
}

static void test_differential_random() {
    std::mt19937_64 rng(12345);
    for (int trial = 0; trial < 20; ++trial) {
        Book b;
        std::vector<RefOrder> ref;
        std::uint64_t seq = 0;
        std::uint64_t next_id = 1;
        std::vector<std::uint64_t> live;
        for (int step = 0; step < 2000; ++step) {
            const int op = static_cast<int>(rng() % 10);
            if (op < 7 || live.empty()) {
                const Side side = (rng() & 1) ? Side::Buy : Side::Sell;
                const std::int64_t price = 95 + static_cast<std::int64_t>(rng() % 11);
                const std::int64_t qty = 1 + static_cast<std::int64_t>(rng() % 20);
                const std::uint64_t id = next_id++;
                auto got = b.add_limit(id, side, price, qty);
                auto want = ref_add(ref, id, side, price, qty, seq);
                CHECK(got.size() == want.size());
                for (std::size_t i = 0; i < got.size(); ++i) {
                    CHECK(got[i].maker_id == want[i].maker_id);
                    CHECK(got[i].taker_id == want[i].taker_id);
                    CHECK(got[i].price == want[i].price);
                    CHECK(got[i].qty == want[i].qty);
                }
                const bool rests = std::any_of(ref.begin(), ref.end(), [id](const RefOrder& o) { return o.id == id; });
                if (rests) live.push_back(id);
            } else {
                const std::size_t k = rng() % live.size();
                const std::uint64_t id = live[k];
                live.erase(live.begin() + static_cast<std::ptrdiff_t>(k));
                const bool in_ref = std::any_of(ref.begin(), ref.end(), [id](const RefOrder& o) { return o.id == id; });
                const bool got = b.cancel(id);
                CHECK(got == in_ref);
                ref.erase(std::remove_if(ref.begin(), ref.end(), [id](const RefOrder& o) { return o.id == id; }), ref.end());
            }
            // Invariants: never crossed; best prices and resting count agree with the reference.
            if (b.has_bid() && b.has_ask()) CHECK(b.best_bid() < b.best_ask());
            std::int64_t ref_bid = -1, ref_ask = 1 << 30;
            bool has_b = false, has_a = false;
            for (const auto& o : ref) {
                if (o.side == Side::Buy) { has_b = true; ref_bid = std::max(ref_bid, o.price); }
                else { has_a = true; ref_ask = std::min(ref_ask, o.price); }
            }
            CHECK(b.has_bid() == has_b && b.has_ask() == has_a);
            if (has_b) CHECK(b.best_bid() == ref_bid);
            if (has_a) CHECK(b.best_ask() == ref_ask);
            CHECK(b.resting_orders() == ref.size());
        }
    }
}

static void test_qty_at_sums_resting_lots() {
    Book b;
    CHECK(b.add_limit(1, Side::Buy, 100, 5).empty());
    CHECK(b.add_limit(2, Side::Buy, 100, 7).empty());
    CHECK(b.add_limit(3, Side::Sell, 103, 4).empty());
    CHECK(b.qty_at(Side::Buy, 100) == 12);
    CHECK(b.qty_at(Side::Sell, 103) == 4);
    CHECK(b.qty_at(Side::Buy, 101) == 0);
    CHECK(b.add_limit(4, Side::Sell, 100, 6).size() == 2);  // fills 5 then 1 at 100
    CHECK(b.qty_at(Side::Buy, 100) == 6);
}

int main() {
    test_price_time_priority();
    test_partial_fill_and_rest();
    test_no_cross_rests();
    test_sweep_levels_at_maker_prices();
    test_cancel();
    test_rejects_bad_input();
    test_qty_at_sums_resting_lots();
    test_differential_random();
    std::printf("all book tests passed\n");
    return 0;
}
