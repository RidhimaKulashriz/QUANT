// Price-time priority limit order book (correctness baseline; not yet the low-latency design).
// Label: SYNTHETIC test harness. Prices are integer ticks, quantities are integer lots.
// This version uses std::map and std::deque and therefore allocates. The hot-path design
// (cache-aligned ladder, intrusive queues, no allocation) is NOT built yet.
#pragma once

#include <cstdint>
#include <deque>
#include <functional>
#include <map>
#include <unordered_map>
#include <vector>

namespace engine {

enum class Side : std::uint8_t { Buy, Sell };

struct Fill {
    std::uint64_t maker_id;
    std::uint64_t taker_id;
    std::int64_t price;
    std::int64_t qty;
};

class Book {
public:
    // Submit a limit order. Crosses against resting orders at their prices (price-time priority),
    // then rests any remainder. Returns the fills in the order they happened.
    std::vector<Fill> add_limit(std::uint64_t id, Side side, std::int64_t price, std::int64_t qty);

    // Remove a resting order. Returns false if the id is not resting.
    bool cancel(std::uint64_t id);

    bool has_bid() const { return !bids_.empty(); }
    bool has_ask() const { return !asks_.empty(); }
    std::int64_t best_bid() const { return bids_.begin()->first; }
    std::int64_t best_ask() const { return asks_.begin()->first; }
    std::size_t resting_orders() const { return index_.size(); }
    // Total resting quantity at one price on one side (0 if none).
    std::int64_t qty_at(Side side, std::int64_t price) const;

private:
    struct Resting {
        std::uint64_t id;
        std::int64_t qty;
    };
    struct Loc {
        Side side;
        std::int64_t price;
    };
    // bids: highest price first; asks: lowest price first.
    std::map<std::int64_t, std::deque<Resting>, std::greater<>> bids_;
    std::map<std::int64_t, std::deque<Resting>> asks_;
    std::unordered_map<std::uint64_t, Loc> index_;

};

}  // namespace engine
