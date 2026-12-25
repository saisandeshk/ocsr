#define main your_main
#include YOURS
#undef main
#include "check.h"

namespace tests { /* so that no name here gets in the way of yours */
/* A table that counts the requests, and can fail at one of them. */
template <class Row>
struct table : source<Row> {
    std::vector<Row> rows; int fails_at = 0; std::size_t at = 0; int requests = 0;
    table(std::vector<Row> rows, int fails_at = 0) : rows(std::move(rows)), fails_at(fails_at) {}
    step next(Row &row) override
    {
        if (++requests == fails_at) return step::error;
        if (at == rows.size()) return step::end;
        row = rows[at++]; return step::row;
    }
    void reset() override { at = 0; }
};
static const std::vector<order> ORDERS = { { 1, 7 }, { 2, 7 }, { 3, 8 }, { 4, 9 }, { 5, 10 }, { 6, 7 } };
static const std::vector<customer> CUSTOMERS = { { 7, 2 }, { 8, 1 }, { 9, 2 } };
static const std::vector<order> LATER(ORDERS.begin() + 1, ORDERS.end()); /* from order 2 on */
static std::string shown(const auto &r)
{
    std::ostringstream o;
    if constexpr (requires { r.id, r.customer; }) o << r.id << ',' << r.customer;
    else if constexpr (requires { r.id, r.segment; }) o << r.id << ',' << r.segment;
    else if constexpr (requires { r.order, r.segment; }) o << r.order << ',' << r.segment;
    else if constexpr (requires { r.segment, r.count; }) o << r.segment << ',' << r.count;
    else o << r;
    return o.str();
}
/* What the next request gives: a row, or how it ended. */
template <class Row>
static std::string ask(source<Row> &s)
{
    Row row{};
    switch (s.next(row)) {
    case step::row: return shown(row);
    case step::end: return "end";
    case step::error: return "error";
    }
    return "something else";
}
/* What all requests give up to the end or an error, which is shown too. */
template <class Row>
static std::string rest(source<Row> &s)
{
    std::string all;
    for (int i = 0; i < 100; i++) { std::string one = ask(s); all += (i ? " " : "") + one; if (one == "end" || one == "error") break; }
    return all;
}
using rows = std::vector<match>;
/* Both ways to count should give these groups. */
static void both_count(const rows &m, const std::string &want)
{
    table<match> a(m), b(m); group_count g(a); sorted_count s(b);
    CHECK_EQ(rest(g), want); CHECK_EQ(rest(s), want);
}

TEST(a_counter_for_each_segment)
{
    table<match> m({ { 2, 2 }, { 3, 1 }, { 4, 2 }, { 6, 2 } }); group_count g(m);
    CHECK_EQ(ask(g), "1,1"); CHECK_EQ(ask(g), "2,3"); CHECK_EQ(ask(g), "end"); CHECK_EQ(ask(g), "end");
}
TEST(neighbors_after_sorting)
{
    table<match> m({ { 2, 2 }, { 3, 1 }, { 4, 2 }, { 6, 2 } }); sorted_count s(m);
    CHECK_EQ(ask(s), "1,1"); CHECK_EQ(ask(s), "2,3"); CHECK_EQ(ask(s), "end"); CHECK_EQ(ask(s), "end");
}
TEST(one_match_is_one_group)
{
    both_count({ { 9, 4 } }, "4,1 end");
}
TEST(the_groups_come_by_increasing_segment)
{
    both_count({ { 1, 300 }, { 2, 9 }, { 3, 10 }, { 4, 300 }, { 5, 2 }, { 6, 1000 }, { 7, 9 } }, "2,1 9,2 10,1 300,2 1000,1 end");
}
TEST(the_smallest_and_the_largest_segment)
{
    both_count({ { 1, 65535 }, { 2, 0 }, { 3, 65535 } }, "0,1 65535,2 end");
}
TEST(rows_that_look_the_same_all_count)
{
    both_count({ { 1, 5 }, { 1, 5 }, { 1, 5 }, { 1, 6 } }, "5,3 6,1 end");
}
TEST(without_matches_there_is_no_group)
{
    table<match> a({}), b({}); group_count g(a); sorted_count s(b);
    CHECK_EQ(ask(g), "end"); CHECK_EQ(ask(g), "end"); CHECK_EQ(ask(s), "end"); CHECK_EQ(ask(s), "end");
}
TEST(all_matches_are_read_before_the_first_group)
{
    table<match> a({ { 1, 1 }, { 2, 2 }, { 3, 3 } }), b(a); group_count g(a); sorted_count s(b);
    CHECK_EQ(ask(g), "1,1"); CHECK_EQ(a.at, 3u); int once = a.requests; CHECK_EQ(rest(g), "2,1 3,1 end"); CHECK_EQ(a.requests, once);
    CHECK_EQ(ask(s), "1,1"); CHECK_EQ(b.at, 3u); once = b.requests; CHECK_EQ(rest(s), "2,1 3,1 end"); CHECK_EQ(b.requests, once);
}
TEST(more_matches_than_sixteen_bits_can_count)
{
    rows many(70000, { 1, 3 }); many.push_back({ 1, 4 });
    both_count(many, "3,70000 4,1 end");
}
TEST(the_counts_add_up_to_the_number_of_matches)
{
    unsigned seed = 7; rows some;
    for (int i = 0; i < 3000; i++) { seed = seed * 1103515245 + 12345; some.push_back({ 1, std::uint16_t((seed >> 16) % 60) }); }
    std::uint64_t want[60] = {}, sum = 0; for (auto &m : some) want[m.segment]++;
    std::string all; for (int i = 0; i < 60; i++) all += std::to_string(i) + "," + std::to_string(want[i]) + " ";
    both_count(some, all + "end");
    table<match> m(some); group_count g(m); for (group row; g.next(row) == step::row;) sum += row.count;
    CHECK_EQ(sum, 3000u);
}
TEST(reset_counts_everything_anew)
{
    table<match> a({ { 1, 2 }, { 2, 1 }, { 3, 2 } }), b(a); group_count g(a); sorted_count s(b);
    CHECK_EQ(ask(g), "1,1"); g.reset(); CHECK_EQ(rest(g), "1,1 2,2 end"); g.reset(); CHECK_EQ(rest(g), "1,1 2,2 end");
    CHECK_EQ(ask(s), "1,1"); s.reset(); CHECK_EQ(rest(s), "1,1 2,2 end"); s.reset(); CHECK_EQ(rest(s), "1,1 2,2 end");
}
TEST(after_an_error_there_is_no_group)
{
    table<match> a({ { 1, 2 }, { 2, 1 }, { 3, 2 } }, 3), b(a); group_count g(a); sorted_count s(b);
    CHECK_EQ(ask(g), "error"); CHECK_EQ(ask(s), "error");
}
}
