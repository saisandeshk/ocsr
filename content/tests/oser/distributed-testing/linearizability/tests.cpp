#define main your_main
#include YOURS
#undef main
#include "check.h"
#include <algorithm>
#include <optional>
#include <random>
#include <string>
#include <vector>

namespace tests {

using History = std::vector<Operation>;
constexpr std::nullopt_t never = std::nullopt;

static Operation put(int id, std::string value, long long called, std::optional<long long> returned) { return {id, Operation::Put, value, called, returned}; }
static Operation get(int id, std::string value, long long called, std::optional<long long> returned) { return {id, Operation::Get, value, called, returned}; }

static std::string shown(const History &history)
{
    std::string all;
    for (const Operation &o : history)
        all += (all.empty() ? "" : ", ") + std::to_string(o.id) + ": " + (o.kind == Operation::Put ? "put " : "get ") + o.value + " " +
               std::to_string(o.called) + "-" + (o.returned ? std::to_string(*o.returned) : "never");
    return all;
}
/* What is wrong with an order, or "". */
static std::string flaw(const std::string &initial, const History &history, const std::vector<int> &order)
{
    std::string value = initial;
    std::vector<const Operation *> done;
    for (int id : order) {
        auto o = std::find_if(history.begin(), history.end(), [&](const Operation &x) { return x.id == id; });
        if (o == history.end())
            return "there is no operation " + std::to_string(id);
        for (const Operation *before : done) {
            if (before->id == id)
                return std::to_string(id) + " is there twice";
            if (o->returned && *o->returned < before->called)
                return std::to_string(id) + " was over before " + std::to_string(before->id) + " was called";
        }
        if (o->kind == Operation::Put)
            value = o->value;
        else if (o->returned && o->value != value)
            return std::to_string(id) + " would have read " + value;
        done.push_back(&*o);
    }
    for (const Operation &o : history)
        if (o.returned && std::none_of(done.begin(), done.end(), [&](const Operation *x) { return x->id == o.id; }))
            return std::to_string(o.id) + " is missing";
    return "";
}
/* "yes", "no" or "inconclusive", or what is wrong with the order that came with a yes. The key holds "1" at first. */
static std::string verdict(const History &history)
{
    Decision d = linearize("1", history);
    if (d.verdict == Verdict::Inconclusive)
        return "inconclusive";
    if (d.verdict == Verdict::Violation)
        return "no";
    std::string f = flaw("1", history, d.order);
    return f.empty() ? "yes" : "yes, but " + f;
}

TEST(a_read_after_a_write)
{
    CHECK_EQ(verdict({put(1, "2", 10, 20), get(2, "2", 30, 40)}), "yes");
    CHECK_EQ(verdict({put(1, "2", 10, 20), get(2, "1", 30, 40)}), "no");
}
TEST(the_first_value_can_be_read)
{
    CHECK_EQ(verdict({get(1, "1", 10, 20)}), "yes");
    CHECK_EQ(verdict({get(1, "2", 10, 20)}), "no");
    CHECK_EQ(verdict({}), "yes");
}
TEST(a_read_during_a_write_sees_either_value)
{
    CHECK_EQ(verdict({put(1, "2", 10, 40), get(2, "1", 20, 30)}), "yes");
    CHECK_EQ(verdict({put(1, "2", 10, 40), get(2, "2", 20, 30)}), "yes");
    CHECK_EQ(verdict({put(1, "2", 10, 40), get(2, "3", 20, 30)}), "no");
}
TEST(once_the_new_value_was_seen_the_old_one_is_gone)
{
    CHECK_EQ(verdict({put(1, "2", 10, 100), get(2, "1", 20, 30), get(3, "2", 40, 50)}), "yes");
    CHECK_EQ(verdict({put(1, "2", 10, 100), get(2, "2", 20, 30), get(3, "1", 40, 50)}), "no");
}
TEST(two_writes_at_once_can_have_either_order)
{
    CHECK_EQ(verdict({put(1, "2", 10, 40), put(2, "3", 20, 30), get(3, "2", 50, 60)}), "yes");
    CHECK_EQ(verdict({put(1, "2", 10, 40), put(2, "3", 20, 30), get(3, "3", 50, 60)}), "yes");
    CHECK_EQ(verdict({put(1, "2", 10, 40), put(2, "3", 20, 30), get(3, "2", 50, 60), get(4, "3", 70, 80)}), "no");
}
TEST(two_writes_in_a_row_have_only_one)
{
    CHECK_EQ(verdict({put(1, "2", 10, 20), put(2, "3", 30, 40), get(3, "3", 50, 60)}), "yes");
    CHECK_EQ(verdict({put(1, "2", 10, 20), put(2, "3", 30, 40), get(3, "2", 50, 60)}), "no");
}
TEST(the_same_value_can_be_written_again)
{
    CHECK_EQ(verdict({put(1, "2", 10, 20), put(2, "1", 30, 40), get(3, "1", 50, 60)}), "yes");
    CHECK_EQ(verdict({put(1, "2", 10, 80), put(2, "1", 20, 70), get(3, "2", 30, 40), get(4, "1", 50, 60)}), "yes");
}
TEST(the_operations_can_come_in_any_order)
{
    CHECK_EQ(verdict({get(9, "2", 30, 40), put(4, "2", 10, 20)}), "yes");
    CHECK_EQ(verdict({get(9, "1", 30, 40), put(4, "2", 10, 20)}), "no");
}
TEST(a_choice_can_turn_out_to_be_wrong_later)
{
    /* All three writes are called before the first read, and the reads leave them only one order. */
    CHECK_EQ(verdict({put(1, "a", 10, 100), put(2, "b", 11, 101), put(3, "c", 12, 102), get(4, "c", 20, 30), get(5, "a", 40, 50), get(6, "b", 60, 70)}), "yes");
    CHECK_EQ(verdict({put(1, "a", 10, 100), put(2, "b", 11, 101), get(4, "b", 20, 30), get(5, "a", 40, 50), get(6, "b", 60, 70)}), "no");
}
TEST(a_write_without_an_answer_may_have_happened)
{
    CHECK_EQ(verdict({put(1, "2", 10, never), get(2, "2", 30, 40)}), "yes");
}
TEST(or_it_may_not)
{
    CHECK_EQ(verdict({put(1, "2", 10, never), get(2, "1", 30, 40)}), "yes");
}
TEST(it_can_happen_long_after_its_call)
{
    CHECK_EQ(verdict({put(1, "2", 10, never), get(2, "1", 30, 40), get(3, "2", 50, 60), get(4, "2", 70, 80)}), "yes");
    CHECK_EQ(verdict({put(1, "2", 10, never), put(2, "3", 20, 30), get(3, "2", 50, 60)}), "yes");
}
TEST(but_not_before_it_and_not_twice)
{
    CHECK_EQ(verdict({get(2, "2", 10, 20), put(1, "2", 30, never)}), "no");
    CHECK_EQ(verdict({put(1, "2", 10, never), get(2, "2", 30, 40), get(3, "1", 50, 60)}), "no");
    CHECK_EQ(verdict({put(1, "2", 10, never), get(2, "2", 20, 30), put(3, "3", 40, 50), get(4, "2", 60, 70)}), "no");
}
TEST(a_read_without_an_answer_says_nothing)
{
    CHECK_EQ(verdict({put(1, "2", 10, 20), get(2, "", 30, never), get(3, "2", 40, 50)}), "yes");
    CHECK_EQ(verdict({put(1, "2", 10, 20), get(2, "1", 30, never), get(3, "2", 40, 50)}), "yes");
}
TEST(eight_operations_at_once)
{
    History h;
    for (int i = 0; i < 4; i++)
        h.push_back(put(i, std::string(1, static_cast<char>('a' + i)), 10 + i, 100 + i));
    for (int i = 0; i < 4; i++)
        h.push_back(get(4 + i, std::string(1, static_cast<char>('d' - i)), 20 + 2 * i, 21 + 2 * i));
    CHECK_EQ(verdict(h), "yes");
    h.back().value = "d";
    CHECK_EQ(verdict(h), "no");
}
TEST(more_than_eight_are_too_many)
{
    History h;
    for (int i = 0; i < 8; i++)
        h.push_back(get(i, "1", 10 * i, 10 * i + 5));
    CHECK_EQ(verdict(h), "yes");
    h.push_back(get(8, "1", 90, never));
    CHECK_EQ(verdict(h), "inconclusive");
    h[8] = get(8, "no such value", 90, 95);
    CHECK_EQ(verdict(h), "inconclusive");
}

/* All orders of all choices of the operations without an answer, one by one. */
static bool can_be_explained(const History &history)
{
    std::vector<int> ids;
    for (const Operation &o : history)
        ids.push_back(o.id);
    std::sort(ids.begin(), ids.end());
    do {
        for (std::size_t n = 0; n <= ids.size(); n++)
            if (flaw("1", history, {ids.begin(), ids.begin() + static_cast<long>(n)}).empty())
                return true;
    } while (std::next_permutation(ids.begin(), ids.end()));
    return false;
}
TEST(small_random_histories)
{
    std::mt19937 numbers(3);
    int yes = 0, no = 0;
    for (int round = 0; round < 1500; round++) {
        std::vector<long long> times{1, 2, 3, 4, 5, 6, 7, 8, 9, 10};
        for (std::size_t i = times.size(); i > 1; i--)
            std::swap(times[i - 1], times[numbers() % i]);
        History h;
        for (int id = 0; id < 5; id++) {
            long long a = times[static_cast<std::size_t>(2 * id)], b = times[static_cast<std::size_t>(2 * id + 1)];
            std::optional<long long> end = std::max(a, b);
            if (numbers() % 5 == 0)
                end = never;
            std::string value = std::to_string(1 + numbers() % 3);
            h.push_back(numbers() % 2 ? put(id, value, std::min(a, b), end) : get(id, value, std::min(a, b), end));
        }
        std::string want = can_be_explained(h) ? "yes" : "no", got = verdict(h);
        ++(want == "yes" ? yes : no);
        CHECK_EQ(got + " for " + shown(h), want + " for " + shown(h));
    }
    CHECK(yes > 100 && no > 100);
}

} // namespace tests
