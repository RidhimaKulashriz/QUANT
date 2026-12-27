// Latency and throughput benchmark for the hot-path FastBook (same workload as bench.cpp).
// Label: SYNTHETIC workload (random orders, fixed seed). Not a market replay.
// Prints one JSON object on stdout. Run via bench/run_bench.sh.
#include "book.hpp"
#include "fast_book.hpp"

#include <algorithm>
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <new>
#include <random>
#include <vector>

using clk = std::chrono::steady_clock;

// Count heap allocations so the "no allocation on the hot path" claim is measured, not asserted.
static std::size_t g_allocs = 0;
static bool g_count = false;
void* operator new(std::size_t n) {
    if (g_count) ++g_allocs;
    void* p = std::malloc(n);
    if (!p) throw std::bad_alloc();
    return p;
}
void operator delete(void* p) noexcept { std::free(p); }
void operator delete(void* p, std::size_t) noexcept { std::free(p); }

struct Op {
    int kind;  // 0 = add (rests), 1 = aggressive add (may cross), 2 = cancel
    std::uint64_t id;
    engine::Side side;
    std::int64_t price;
    std::int64_t qty;
};

constexpr std::int64_t kBase = 9920;  // maps prices 9950..10050 into the 256-tick window

static double pct(std::vector<double>& v, double p) {
    std::size_t k = static_cast<std::size_t>(p * (v.size() - 1));
    std::nth_element(v.begin(), v.begin() + k, v.end());
    return v[k];
}

int main(int argc, char** argv) {
    const std::size_t n = argc > 1 ? std::strtoull(argv[1], nullptr, 10) : 1000000;
    const std::uint64_t seed = 12345;
    std::mt19937_64 rng(seed);

    // Build the workload first so generation cost is not timed.
    std::vector<Op> ops;
    ops.reserve(n);
    std::vector<std::uint64_t> live;
    std::uint64_t next_id = 1;
    for (std::size_t i = 0; i < n; ++i) {
        const double u = std::uniform_real_distribution<double>(0, 1)(rng);
        if (u < 0.10 && !live.empty()) {
            std::size_t k = rng() % live.size();
            ops.push_back({2, live[k], engine::Side::Buy, 0, 0});
            live[k] = live.back();
            live.pop_back();
            continue;
        }
        const bool buy = rng() & 1;
        const std::int64_t mid = 10000;
        // 70% rest inside the spread, 30% aggressive (price crosses mid)
        const bool aggressive = u > 0.80;
        std::int64_t off = static_cast<std::int64_t>(rng() % 50) + 1;
        std::int64_t price = buy ? (aggressive ? mid + off : mid - off)
                                 : (aggressive ? mid - off : mid + off);
        const std::int64_t qty = static_cast<std::int64_t>(rng() % 100) + 1;
        ops.push_back({aggressive ? 1 : 0, next_id, buy ? engine::Side::Buy : engine::Side::Sell, price, qty});
        live.push_back(next_id);
        ++next_id;
    }

    engine::FastBook book(1u << 20);
    std::vector<engine::Fill> fbuf(256);
    std::vector<double> lat;
    lat.reserve(n);
    std::size_t fills = 0;
    // Warm-up: first 10% not timed for latency percentiles.
    const std::size_t warm = n / 10;
    g_count = true;
    const auto t0 = clk::now();
    for (std::size_t i = 0; i < n; ++i) {
        const Op& o = ops[i];
        const auto a = clk::now();
        if (o.kind == 2) {
            book.cancel(o.id);
        } else {
            const std::int64_t r = book.add_limit(o.id, o.side, static_cast<std::int32_t>(o.price - kBase), o.qty, fbuf.data(), fbuf.size());
            if (r > 0) fills += static_cast<std::size_t>(r);
        }
        const auto b = clk::now();
        if (i >= warm) lat.push_back(std::chrono::duration<double, std::nano>(b - a).count());
    }
    const auto t1 = clk::now();
    g_count = false;
    const double total_s = std::chrono::duration<double>(t1 - t0).count();

    const double p50 = pct(lat, 0.50), p90 = pct(lat, 0.90), p99 = pct(lat, 0.99), p999 = pct(lat, 0.999);
    std::printf(
        "{\"label\":\"SYNTHETIC\",\"workload\":\"10%% cancel, 70%% resting limit orders, 20%% aggressive orders (may cross)\","
        "\"ops\":%zu,\"timed_ops\":%zu,\"seed\":%llu,\"total_seconds\":%.6f,\"ops_per_second\":%.0f,"
        "\"latency_ns\":{\"p50\":%.1f,\"p90\":%.1f,\"p99\":%.1f,\"p99_9\":%.1f},"
        "\"fills\":%zu,\"resting_orders_end\":%zu,\"allocations_in_timed_loop\":%zu,"
        "\"note\":\"each op is timed with steady_clock; the timer overhead was not measured separately; measured as-is, not optimised\"}\n",
        n, lat.size(), static_cast<unsigned long long>(seed), total_s, n / total_s,
        p50, p90, p99, p999, fills, book.resting_orders(), g_allocs);
    return 0;
}
