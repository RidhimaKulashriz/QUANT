// Latency and throughput benchmark for the correctness baseline book.
// Label: SYNTHETIC workload (random orders, fixed seed). Not a market replay.
// Prints one JSON object on stdout. Run via bench/run_bench.sh.
#include "book.hpp"

#include <algorithm>
#include <chrono>
#include <cstdio>
#include <random>
#include <vector>

using clk = std::chrono::steady_clock;

struct Op {
    int kind;  // 0 = add (rests), 1 = aggressive add (may cross), 2 = cancel
    std::uint64_t id;
    engine::Side side;
    std::int64_t price;
    std::int64_t qty;
};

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

    engine::Book book;
    std::vector<double> lat;
    lat.reserve(n);
    std::size_t fills = 0;
    // Warm-up: first 10% not timed for latency percentiles.
    const std::size_t warm = n / 10;
    const auto t0 = clk::now();
    for (std::size_t i = 0; i < n; ++i) {
        const Op& o = ops[i];
        const auto a = clk::now();
        if (o.kind == 2) {
            book.cancel(o.id);
        } else {
            fills += book.add_limit(o.id, o.side, o.price, o.qty).size();
        }
        const auto b = clk::now();
        if (i >= warm) lat.push_back(std::chrono::duration<double, std::nano>(b - a).count());
    }
    const auto t1 = clk::now();
    const double total_s = std::chrono::duration<double>(t1 - t0).count();

    const double p50 = pct(lat, 0.50), p90 = pct(lat, 0.90), p99 = pct(lat, 0.99), p999 = pct(lat, 0.999);
    std::printf(
        "{\"label\":\"SYNTHETIC\",\"workload\":\"10%% cancel, 70%% resting limit orders, 20%% aggressive orders (may cross)\","
        "\"ops\":%zu,\"timed_ops\":%zu,\"seed\":%llu,\"total_seconds\":%.6f,\"ops_per_second\":%.0f,"
        "\"latency_ns\":{\"p50\":%.1f,\"p90\":%.1f,\"p99\":%.1f,\"p99_9\":%.1f},"
        "\"fills\":%zu,\"resting_orders_end\":%zu,\"allocates_on_hot_path\":true,"
        "\"note\":\"each op is timed with steady_clock; the timer overhead was not measured separately; measured as-is, not optimised\"}\n",
        n, lat.size(), static_cast<unsigned long long>(seed), total_s, n / total_s,
        p50, p90, p99, p999, fills, book.resting_orders());
    return 0;
}
