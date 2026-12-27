// Label: SYNTHETIC test harness. Correctness baseline (allocates; see include/book.hpp).
#include "book.hpp"

#include <algorithm>

namespace engine {

std::vector<Fill> Book::add_limit(std::uint64_t id, Side side, std::int64_t price, std::int64_t qty) {
    std::vector<Fill> fills;
    if (qty <= 0 || index_.count(id) != 0) {
        return fills;  // reject non-positive quantity and duplicate resting ids
    }
    std::int64_t rem = qty;

    if (side == Side::Buy) {
        while (rem > 0 && !asks_.empty() && asks_.begin()->first <= price) {
            auto lvl = asks_.begin();
            auto& q = lvl->second;
            while (rem > 0 && !q.empty()) {
                Resting& maker = q.front();
                const std::int64_t take = std::min(rem, maker.qty);
                fills.push_back(Fill{maker.id, id, lvl->first, take});
                rem -= take;
                maker.qty -= take;
                if (maker.qty == 0) {
                    index_.erase(maker.id);
                    q.pop_front();
                }
            }
            if (q.empty()) {
                asks_.erase(lvl);
            }
        }
    } else {
        while (rem > 0 && !bids_.empty() && bids_.begin()->first >= price) {
            auto lvl = bids_.begin();
            auto& q = lvl->second;
            while (rem > 0 && !q.empty()) {
                Resting& maker = q.front();
                const std::int64_t take = std::min(rem, maker.qty);
                fills.push_back(Fill{maker.id, id, lvl->first, take});
                rem -= take;
                maker.qty -= take;
                if (maker.qty == 0) {
                    index_.erase(maker.id);
                    q.pop_front();
                }
            }
            if (q.empty()) {
                bids_.erase(lvl);
            }
        }
    }

    if (rem > 0) {
        if (side == Side::Buy) {
            bids_[price].push_back(Resting{id, rem});
        } else {
            asks_[price].push_back(Resting{id, rem});
        }
        index_[id] = Loc{side, price};
    }
    return fills;
}

bool Book::cancel(std::uint64_t id) {
    auto it = index_.find(id);
    if (it == index_.end()) {
        return false;
    }
    const Loc loc = it->second;
    index_.erase(it);
    auto erase_from = [id](auto& ladder, std::int64_t price) {
        auto lvl = ladder.find(price);
        auto& q = lvl->second;
        q.erase(std::find_if(q.begin(), q.end(), [id](const auto& r) { return r.id == id; }));
        if (q.empty()) {
            ladder.erase(lvl);
        }
    };
    if (loc.side == Side::Buy) {
        erase_from(bids_, loc.price);
    } else {
        erase_from(asks_, loc.price);
    }
    return true;
}

std::int64_t Book::qty_at(Side side, std::int64_t price) const {
    std::int64_t total = 0;
    if (side == Side::Buy) {
        auto it = bids_.find(price);
        if (it != bids_.end())
            for (const Resting& r : it->second) total += r.qty;
    } else {
        auto it = asks_.find(price);
        if (it != asks_.end())
            for (const Resting& r : it->second) total += r.qty;
    }
    return total;
}

}  // namespace engine
