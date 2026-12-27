// Hot-path order book. Label: SYNTHETIC test harness; same semantics as engine::Book.
//
// What is different from the baseline (include/book.hpp):
//  - Prices live in a fixed window of ticks [0, kTicks). Orders outside the window are rejected.
//  - Orders are stored in a preallocated pool with a free list. No allocation on add/cancel.
//  - Resting ids are found through a preallocated open-addressing index (linear probing,
//    backward-shift deletion). No allocation.
//  - Each price level is an intrusive doubly linked FIFO over pool nodes (price-time priority).
//  - Best bid and best ask are kept as indices; when a level empties, the best moves by scanning
//    within the window (cost is the number of empty ticks crossed).
//  - Fills are written into a caller buffer. If more fills happen than the buffer holds, the
//    returned count is still the full number, and only the first `cap` are stored.
//
// Same rules as the baseline: reject quantity <= 0 and duplicate RESTING ids; fill at the
// resting order's price; price-time priority; the remainder rests.
#pragma once

#include <cstdint>
#include <cstddef>
#include <vector>

#include "book.hpp"

namespace engine {

class FastBook {
public:
    static constexpr std::int32_t kTicks = 256;           // price window size
    static constexpr std::int32_t kNil = -1;

    // capacity: maximum resting orders at once (pool size). Index is 2x capacity (power of two).
    explicit FastBook(std::size_t capacity);

    // Returns the number of fills (may exceed `cap`), or -1 if the order was rejected.
    // price is a tick index in [0, kTicks).
    std::int64_t add_limit(std::uint64_t id, Side side, std::int32_t price, std::int64_t qty,
                           Fill* out, std::size_t cap);

    bool cancel(std::uint64_t id);

    bool has_bid() const { return best_bid_ != kNil; }
    bool has_ask() const { return best_ask_ != kNil; }
    std::int32_t best_bid() const { return best_bid_; }
    std::int32_t best_ask() const { return best_ask_; }
    std::size_t resting_orders() const { return live_; }
    std::int64_t qty_at(Side side, std::int32_t price) const;

private:
    struct Node {
        std::uint64_t id;
        std::int64_t qty;
        std::int32_t prev, next;
        std::int32_t price;
        std::uint8_t side;
    };
    struct Level {
        std::int32_t head = kNil, tail = kNil;
        std::int64_t total = 0;
    };

    // index: open addressing; slots hold node index or kNil (empty).
    std::int32_t find_node(std::uint64_t id) const;
    void index_insert(std::uint64_t id, std::int32_t node);
    void index_erase(std::uint64_t id);
    std::size_t slot_of(std::uint64_t id) const;

    void unlink(std::int32_t n);
    void link_tail(std::int32_t n);
    void free_node(std::int32_t n);
    void rescan_best_bid();
    void rescan_best_ask();

    std::vector<Node> nodes_;
    std::vector<std::int32_t> free_;
    std::vector<std::int32_t> slots_;
    std::size_t mask_;
    std::vector<Level> bids_, asks_;
    std::int32_t best_bid_ = kNil, best_ask_ = kNil;
    std::size_t live_ = 0;
};

}  // namespace engine
