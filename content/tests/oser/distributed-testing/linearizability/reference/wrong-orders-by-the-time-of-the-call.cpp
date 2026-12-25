#include "history.h"

#include <algorithm>

namespace {

constexpr std::size_t MOST = 8; /* there are 40320 orders of eight operations */

class Search {
public:
    explicit Search(const std::vector<Operation> &history) : history(history), placed(history.size())
    {
    }

    /* Whether the operations that are left can follow while the key holds this value. */
    bool go_on(const std::string &value)
    {
        if (is_complete())
            return true;
        for (std::size_t i = 0; i < history.size(); i++) {
            const Operation &o = history[i];
            if (placed[i] || !is_ready(o) || (o.kind == Operation::Get && o.value != value))
                continue;
            placed[i] = true;
            order.push_back(o.id);
            if (go_on(o.kind == Operation::Put ? o.value : value))
                return true;
            order.pop_back();
            placed[i] = false;
        }
        return false;
    }

    std::vector<int> order;

private:
    /* What was never answered does not have to have happened. */
    bool is_complete() const
    {
        for (std::size_t i = 0; i < history.size(); i++)
            if (!placed[i] && history[i].returned)
                return false;
        return true;
    }

    /* Whether all operations that were over before this one was called have been placed. */
    bool is_ready(const Operation &o) const
    {
        for (std::size_t i = 0; i < history.size(); i++)
            if (!placed[i] && history[i].returned && *history[i].returned < o.called)
                return false;
        return true;
    }

    const std::vector<Operation> &history;
    std::vector<bool> placed;
};

} // namespace

Decision linearize(const std::string &initial, const std::vector<Operation> &history)
{
    if (history.size() > MOST)
        return {Verdict::Inconclusive, {}};
    std::vector<Operation> known;
    std::string value = initial;
    for (const Operation &o : history)
        if (o.kind == Operation::Put || o.returned) /* a read without an answer says nothing and changes nothing */
            known.push_back(o);
    std::sort(known.begin(), known.end(), [](const Operation &a, const Operation &b) { return a.called < b.called; });
    std::vector<int> order;
    for (const Operation &o : known) {
        if (o.kind == Operation::Put)
            value = o.value;
        else if (o.value != value)
            return {Verdict::Violation, {}};
        order.push_back(o.id);
    }
    return {Verdict::Linearizable, order};
}
