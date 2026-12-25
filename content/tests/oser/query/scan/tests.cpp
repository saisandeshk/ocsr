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

TEST(a_scan_gives_one_row_at_each_request)
{
    scan<order> s(ORDERS);
    CHECK_EQ(ask(s), "1,7"); CHECK_EQ(ask(s), "2,7"); CHECK_EQ(ask(s), "3,8");
}
TEST(after_the_last_row_a_scan_ends_and_stays_at_its_end)
{
    scan<customer> s(CUSTOMERS);
    CHECK_EQ(rest(s), "7,2 8,1 9,2 end");
    CHECK_EQ(ask(s), "end"); CHECK_EQ(ask(s), "end");
}
TEST(a_scan_of_an_empty_table_ends_at_once)
{
    std::vector<order> none; scan<order> s(none);
    CHECK_EQ(ask(s), "end"); s.reset(); CHECK_EQ(ask(s), "end");
}
TEST(reset_begins_again_from_the_middle_and_from_the_end)
{
    scan<customer> s(CUSTOMERS);
    ask(s); ask(s); s.reset(); CHECK_EQ(rest(s), "7,2 8,1 9,2 end");
    s.reset(); CHECK_EQ(rest(s), "7,2 8,1 9,2 end");
}
TEST(two_scans_of_a_table_do_not_disturb_each_other)
{
    scan<order> a(ORDERS), b(ORDERS);
    ask(a); ask(a); CHECK_EQ(ask(b), "1,7"); CHECK_EQ(ask(a), "3,8"); b.reset(); CHECK_EQ(ask(a), "4,9");
}
TEST(a_filter_keeps_the_orders_from_the_minimum_on)
{
    table<order> t(ORDERS); filter f(t, 3);
    CHECK_EQ(rest(f), "3,8 4,9 5,10 6,7 end");
}
TEST(an_order_that_does_not_pass_is_not_the_end)
{
    table<order> t({ { 1, 1 }, { 5, 2 }, { 2, 3 }, { 1, 4 }, { 9, 5 }, { 3, 6 } }); filter f(t, 5);
    CHECK_EQ(rest(f), "5,2 9,5 end");
}
TEST(a_filter_that_nothing_passes_ends)
{
    table<order> t(ORDERS); filter f(t, 7);
    CHECK_EQ(ask(f), "end"); CHECK_EQ(ask(f), "end");
}
TEST(the_smallest_and_the_largest_minimum)
{
    table<order> t({ { 0, 1 }, { 65534, 2 }, { 65535, 3 } });
    filter all(t, 0); CHECK_EQ(rest(all), "0,1 65534,2 65535,3 end");
    t.reset(); filter last(t, 65535); CHECK_EQ(rest(last), "65535,3 end");
}
TEST(a_filter_looks_at_no_more_orders_than_it_needs)
{
    table<order> t(ORDERS); filter f(t, 2);
    CHECK_EQ(t.requests, 0);
    CHECK_EQ(ask(f), "2,7"); CHECK_EQ(t.requests, 2);
    CHECK_EQ(ask(f), "3,8"); CHECK_EQ(t.requests, 3);
}
TEST(a_projection_keeps_customers_that_occur_again)
{
    table<order> t(ORDERS); projection p(t);
    CHECK_EQ(rest(p), "7 7 8 9 10 7 end"); CHECK_EQ(ask(p), "end");
}
TEST(the_example_of_the_exercise)
{
    scan<order> s(ORDERS); filter f(s, 2); projection p(f);
    CHECK_EQ(rest(p), "7 8 9 10 7 end");
}
TEST(reset_goes_down_to_the_table)
{
    scan<order> s(ORDERS); filter f(s, 2); projection p(f);
    CHECK_EQ(ask(p), "7"); CHECK_EQ(ask(p), "8"); p.reset(); CHECK_EQ(rest(p), "7 8 9 10 7 end");
    p.reset(); CHECK_EQ(rest(p), "7 8 9 10 7 end");
}
TEST(an_error_is_not_the_end)
{
    table<order> a(ORDERS, 4), b(ORDERS, 4), c(ORDERS, 1);
    filter f(a, 2); CHECK_EQ(rest(f), "2,7 3,8 error");
    projection p(b); CHECK_EQ(rest(p), "7 7 8 error");
    filter under(c, 2); projection over(under); CHECK_EQ(ask(over), "error");
}
}
