// Differential test: FastBook must match the baseline Book step by step.
// Label: SYNTHETIC random workload, fixed seeds.
#include <string>
#include "book.hpp"
#include "fast_book.hpp"

#include <cstdio>
#include <cstdlib>
#include <random>
#include <vector>

#define CHECK(cond)                                                                 \
    do {                                                                            \
        if (!(cond)) {                                                              \
            std::fprintf(stderr, "CHECK failed %s:%d: %s\n", __FILE__, __LINE__, #cond); \
            std::exit(1);                                                           \
        }                                                                           \
    } while (0)

using engine::Book;
using engine::FastBook;
using engine::Side;

static void run_seed(std::uint64_t seed, int steps) {
    std::mt19937_64 rng(seed);
    Book ref;
    FastBook fast(1 << 14);
    std::vector<std::uint64_t> ids;  // ids we have sent (resting or not)
    std::uint64_t next_id = 1;
    std::vector<engine::Fill> buf(4096);
    for (int s = 0; s < steps; ++s) {
        const int op = static_cast<int>(rng() % 100);
        if (op < 15 && !ids.empty()) {  // cancel some id (maybe already gone)
            const std::uint64_t id = ids[rng() % ids.size()];
            CHECK(ref.cancel(id) == fast.cancel(id));
        } else if (op < 18 && !ids.empty()) {  // duplicate id: must be rejected by both if resting
            const std::uint64_t id = ids[rng() % ids.size()];
            const std::int64_t q = static_cast<std::int64_t>(rng() % 20) + 1;
            const std::int32_t p = 100 + static_cast<std::int32_t>(rng() % 40);
            const auto rf = ref.add_limit(id, Side::Buy, p, q);
            const std::int64_t ff = fast.add_limit(id, Side::Buy, p, q, buf.data(), buf.size());
            // Baseline reports a rejection as an empty fill list; FastBook returns -1.
            if (ff == -1) CHECK(rf.empty());
            else CHECK(static_cast<std::int64_t>(rf.size()) == ff);
        } else {
            const std::uint64_t id = next_id++;
            const Side side = (rng() & 1) ? Side::Buy : Side::Sell;
            const std::int32_t p = 108 + static_cast<std::int32_t>(rng() % 40);  // window 108..147
            const std::int64_t q = static_cast<std::int64_t>(rng() % 30) + 1;
            ids.push_back(id);
            const auto rf = ref.add_limit(id, side, p, q);
            const std::int64_t ff = fast.add_limit(id, side, p, q, buf.data(), buf.size());
            CHECK(static_cast<std::int64_t>(rf.size()) == ff);
            for (std::size_t i = 0; i < rf.size() && i < buf.size(); ++i) {
                CHECK(rf[i].maker_id == buf[i].maker_id);
                CHECK(rf[i].taker_id == buf[i].taker_id);
                CHECK(rf[i].price == buf[i].price);
                CHECK(rf[i].qty == buf[i].qty);
            }
        }
        // state must agree after every step
        CHECK(ref.resting_orders() == fast.resting_orders());
        CHECK(ref.has_bid() == fast.has_bid());
        CHECK(ref.has_ask() == fast.has_ask());
        if (ref.has_bid()) CHECK(ref.best_bid() == fast.best_bid());
        if (ref.has_ask()) CHECK(ref.best_ask() == fast.best_ask());
        if (s % 50 == 0) {
            for (std::int32_t p = 108; p < 148; ++p) {
                CHECK(ref.qty_at(Side::Buy, p) == fast.qty_at(Side::Buy, p));
                CHECK(ref.qty_at(Side::Sell, p) == fast.qty_at(Side::Sell, p));
            }
        }
    }
}

static void test_rejections() {
    FastBook f(8);
    CHECK(f.add_limit(1, Side::Buy, 10, 0, nullptr, 0) == -1);      // zero qty
    CHECK(f.add_limit(1, Side::Buy, 10, -5, nullptr, 0) == -1);     // negative qty
    CHECK(f.add_limit(1, Side::Buy, 300, 5, nullptr, 0) == -1);     // outside window
    CHECK(f.add_limit(1, Side::Buy, 10, 5, nullptr, 0) == 0);
    CHECK(f.add_limit(1, Side::Sell, 20, 5, nullptr, 0) == -1);     // duplicate resting id
    CHECK(f.resting_orders() == 1);
}

static void test_fill_buffer_overflow_counts_all() {
    FastBook f(64);
    for (std::uint64_t i = 1; i <= 10; ++i) f.add_limit(i, Side::Sell, 50, 1, nullptr, 0);
    engine::Fill out[3];
    const std::int64_t n = f.add_limit(100, Side::Buy, 50, 10, out, 3);
    CHECK(n == 10);  // full count reported
    CHECK(out[0].qty == 1 && out[2].qty == 1);
}

int main(int argc, char** argv) {
    const std::uint64_t seeds = argc > 1 ? std::stoull(argv[1]) : 20;
    test_rejections();
    test_fill_buffer_overflow_counts_all();
    for (std::uint64_t seed = 1; seed <= seeds; ++seed) run_seed(seed, 2000);
    std::printf("fast book: rejections, overflow count, and %llu x 2000-step differential runs passed\n", static_cast<unsigned long long>(seeds));
    return 0;
}
