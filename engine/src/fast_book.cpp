// Label: SYNTHETIC test harness. Hot-path book; see include/fast_book.hpp.
#include "fast_book.hpp"

#include <algorithm>

namespace engine {

namespace {
// splitmix64 finaliser: spreads sequential ids across the index.
inline std::uint64_t mix(std::uint64_t x) {
    x += 0x9E3779B97F4A7C15ull;
    x = (x ^ (x >> 30)) * 0xBF58476D1CE4E5B9ull;
    x = (x ^ (x >> 27)) * 0x94D049BB133111EBull;
    return x ^ (x >> 31);
}
}  // namespace

FastBook::FastBook(std::size_t capacity)
    : nodes_(capacity), slots_(0), bids_(kTicks), asks_(kTicks) {
    std::size_t idx = 1;
    while (idx < 2 * capacity) idx <<= 1;
    slots_.assign(idx, kNil);
    mask_ = idx - 1;
    free_.reserve(capacity);
    for (std::size_t i = capacity; i-- > 0;) free_.push_back(static_cast<std::int32_t>(i));
}

std::size_t FastBook::slot_of(std::uint64_t id) const {
    return static_cast<std::size_t>(mix(id)) & mask_;
}

std::int32_t FastBook::find_node(std::uint64_t id) const {
    for (std::size_t s = slot_of(id);; s = (s + 1) & mask_) {
        const std::int32_t n = slots_[s];
        if (n == kNil) return kNil;
        if (nodes_[static_cast<std::size_t>(n)].id == id) return n;
    }
}

void FastBook::index_insert(std::uint64_t id, std::int32_t node) {
    std::size_t s = slot_of(id);
    while (slots_[s] != kNil) s = (s + 1) & mask_;
    slots_[s] = node;
}

void FastBook::index_erase(std::uint64_t id) {
    // Find the slot holding id.
    std::size_t hole = slot_of(id);
    while (nodes_[static_cast<std::size_t>(slots_[hole])].id != id) hole = (hole + 1) & mask_;
    // Backward-shift: move later entries of the probe run into the hole when allowed.
    std::size_t s = hole;
    for (;;) {
        s = (s + 1) & mask_;
        if (slots_[s] == kNil) break;
        const std::size_t home = slot_of(nodes_[static_cast<std::size_t>(slots_[s])].id);
        // Move slots_[s] to hole if its home is not cyclically in (hole, s].
        const bool in_range = (hole <= s) ? (home > hole && home <= s) : (home > hole || home <= s);
        if (!in_range) {
            slots_[hole] = slots_[s];
            hole = s;
        }
    }
    slots_[hole] = kNil;
}

void FastBook::unlink(std::int32_t n) {
    Node& nd = nodes_[static_cast<std::size_t>(n)];
    Level& lv = (nd.side == static_cast<std::uint8_t>(Side::Buy)) ? bids_[nd.price] : asks_[nd.price];
    if (nd.prev != kNil) nodes_[static_cast<std::size_t>(nd.prev)].next = nd.next;
    else lv.head = nd.next;
    if (nd.next != kNil) nodes_[static_cast<std::size_t>(nd.next)].prev = nd.prev;
    else lv.tail = nd.prev;
    lv.total -= nd.qty;
}

void FastBook::link_tail(std::int32_t n) {
    Node& nd = nodes_[static_cast<std::size_t>(n)];
    Level& lv = (nd.side == static_cast<std::uint8_t>(Side::Buy)) ? bids_[nd.price] : asks_[nd.price];
    nd.prev = lv.tail;
    nd.next = kNil;
    if (lv.tail != kNil) nodes_[static_cast<std::size_t>(lv.tail)].next = n;
    else lv.head = n;
    lv.tail = n;
    lv.total += nd.qty;
}

void FastBook::free_node(std::int32_t n) {
    free_.push_back(n);
    --live_;
}

void FastBook::rescan_best_bid() {
    best_bid_ = kNil;
    for (std::int32_t p = kTicks - 1; p >= 0; --p) {
        if (bids_[static_cast<std::size_t>(p)].head != kNil) { best_bid_ = p; return; }
    }
}

void FastBook::rescan_best_ask() {
    best_ask_ = kNil;
    for (std::int32_t p = 0; p < kTicks; ++p) {
        if (asks_[static_cast<std::size_t>(p)].head != kNil) { best_ask_ = p; return; }
    }
}

std::int64_t FastBook::add_limit(std::uint64_t id, Side side, std::int32_t price, std::int64_t qty,
                                 Fill* out, std::size_t cap) {
    if (qty <= 0 || price < 0 || price >= kTicks || find_node(id) != kNil) return -1;

    std::int64_t rem = qty;
    std::int64_t nfills = 0;
    auto record = [&](std::uint64_t maker, std::int32_t p, std::int64_t take) {
        if (static_cast<std::size_t>(nfills) < cap) {
            out[nfills] = Fill{maker, id, p, take};
        }
        ++nfills;
    };

    if (side == Side::Buy) {
        while (rem > 0 && best_ask_ != kNil && best_ask_ <= price) {
            Level& lv = asks_[static_cast<std::size_t>(best_ask_)];
            const std::int32_t lvl_price = best_ask_;
            while (rem > 0 && lv.head != kNil) {
                const std::int32_t m = lv.head;
                Node& mk = nodes_[static_cast<std::size_t>(m)];
                const std::int64_t take = std::min(rem, mk.qty);
                record(mk.id, lvl_price, take);
                rem -= take;
                mk.qty -= take;
                lv.total -= take;
                if (mk.qty == 0) {
                    lv.head = mk.next;
                    if (lv.head != kNil) nodes_[static_cast<std::size_t>(lv.head)].prev = kNil;
                    else lv.tail = kNil;
                    index_erase(mk.id);
                    free_node(m);
                }
            }
            if (lv.head == kNil) rescan_best_ask();
        }
    } else {
        while (rem > 0 && best_bid_ != kNil && best_bid_ >= price) {
            Level& lv = bids_[static_cast<std::size_t>(best_bid_)];
            const std::int32_t lvl_price = best_bid_;
            while (rem > 0 && lv.head != kNil) {
                const std::int32_t m = lv.head;
                Node& mk = nodes_[static_cast<std::size_t>(m)];
                const std::int64_t take = std::min(rem, mk.qty);
                record(mk.id, lvl_price, take);
                rem -= take;
                mk.qty -= take;
                lv.total -= take;
                if (mk.qty == 0) {
                    lv.head = mk.next;
                    if (lv.head != kNil) nodes_[static_cast<std::size_t>(lv.head)].prev = kNil;
                    else lv.tail = kNil;
                    index_erase(mk.id);
                    free_node(m);
                }
            }
            if (lv.head == kNil) rescan_best_bid();
        }
    }

    if (rem > 0) {
        if (free_.empty()) return nfills;  // pool exhausted: remainder is not rested (documented)
        const std::int32_t n = free_.back();
        free_.pop_back();
        ++live_;
        Node& nd = nodes_[static_cast<std::size_t>(n)];
        nd.id = id;
        nd.qty = rem;
        nd.price = price;
        nd.side = static_cast<std::uint8_t>(side);
        link_tail(n);
        index_insert(id, n);
        if (side == Side::Buy) {
            if (best_bid_ == kNil || price > best_bid_) best_bid_ = price;
        } else {
            if (best_ask_ == kNil || price < best_ask_) best_ask_ = price;
        }
    }
    return nfills;
}

bool FastBook::cancel(std::uint64_t id) {
    const std::int32_t n = find_node(id);
    if (n == kNil) return false;
    const Node nd = nodes_[static_cast<std::size_t>(n)];
    unlink(n);
    index_erase(id);
    free_node(n);
    if (nd.side == static_cast<std::uint8_t>(Side::Buy)) {
        if (bids_[static_cast<std::size_t>(nd.price)].head == kNil && nd.price == best_bid_) rescan_best_bid();
    } else {
        if (asks_[static_cast<std::size_t>(nd.price)].head == kNil && nd.price == best_ask_) rescan_best_ask();
    }
    return true;
}

std::int64_t FastBook::qty_at(Side side, std::int32_t price) const {
    if (price < 0 || price >= kTicks) return 0;
    return side == Side::Buy ? bids_[static_cast<std::size_t>(price)].total
                             : asks_[static_cast<std::size_t>(price)].total;
}

}  // namespace engine
