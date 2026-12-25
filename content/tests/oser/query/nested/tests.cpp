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

TEST(an_order_meets_its_customer)
{
    table<order> o({ { 3, 8 } }); table<customer> c({ { 8, 1 } }); nested_join j(o, c);
    CHECK_EQ(rest(j), "3,1 end"); CHECK_EQ(ask(j), "end"); CHECK_EQ(ask(j), "end");
}
TEST(an_order_without_a_customer_gives_no_row)
{
    table<order> o({ { 5, 10 } }); table<customer> c(CUSTOMERS); nested_join j(o, c);
    CHECK_EQ(rest(j), "end"); CHECK_EQ(j.comparisons(), 3u);
}
TEST(every_order_is_compared_with_every_customer)
{
    table<order> o({ { 4, 9 }, { 6, 7 }, { 3, 8 } }); table<customer> c(CUSTOMERS); nested_join j(o, c);
    CHECK_EQ(rest(j), "4,2 6,2 3,1 end"); CHECK_EQ(j.comparisons(), 9u);
}
TEST(the_example_of_the_exercise)
{
    table<order> o(LATER); table<customer> c(CUSTOMERS); nested_join j(o, c);
    CHECK_EQ(rest(j), "2,2 3,1 4,2 6,2 end"); CHECK_EQ(j.comparisons(), 15u);
}
TEST(two_customers_with_the_same_key_give_two_rows)
{
    table<order> o({ { 1, 7 }, { 2, 8 } }); table<customer> c({ { 7, 1 }, { 8, 5 }, { 7, 2 } }); nested_join j(o, c);
    CHECK_EQ(rest(j), "1,1 1,2 2,5 end");
}
TEST(two_orders_and_three_customers_with_one_key_give_six_rows)
{
    table<order> o({ { 1, 7 }, { 2, 7 } }); table<customer> c({ { 7, 4 }, { 7, 5 }, { 7, 6 } }); nested_join j(o, c);
    CHECK_EQ(rest(j), "1,4 1,5 1,6 2,4 2,5 2,6 end");
}
TEST(rows_that_look_the_same_are_all_there)
{
    table<order> o({ { 1, 7 }, { 1, 7 } }); table<customer> c({ { 7, 4 }, { 7, 4 } }); nested_join j(o, c);
    CHECK_EQ(rest(j), "1,4 1,4 1,4 1,4 end");
}
TEST(it_stops_at_a_match_and_goes_on_from_there)
{
    table<order> o(LATER); table<customer> c(CUSTOMERS); nested_join j(o, c);
    CHECK_EQ(j.comparisons(), 0u);
    CHECK_EQ(ask(j), "2,2"); CHECK_EQ(j.comparisons(), 1u); CHECK_EQ(o.requests, 1);
    CHECK_EQ(ask(j), "3,1"); CHECK_EQ(j.comparisons(), 5u); CHECK_EQ(o.requests, 2);
}
TEST(without_orders_or_without_customers_there_are_no_rows)
{
    table<order> o(ORDERS), no_orders({}); table<customer> c(CUSTOMERS), no_customers({});
    nested_join a(no_orders, c), b(o, no_customers);
    CHECK_EQ(ask(a), "end"); CHECK_EQ(ask(a), "end");
    CHECK_EQ(ask(b), "end"); CHECK_EQ(ask(b), "end");
}
TEST(the_smallest_and_the_largest_key)
{
    table<order> o({ { 1, 65535 }, { 2, 0 } }); table<customer> c({ { 0, 3 }, { 65535, 4 } }); nested_join j(o, c);
    CHECK_EQ(rest(j), "1,4 2,3 end");
}
TEST(reset_begins_again_from_the_middle_and_from_the_end)
{
    table<order> o(LATER); table<customer> c({ { 7, 2 }, { 7, 3 }, { 8, 1 } }); nested_join j(o, c);
    CHECK_EQ(ask(j), "2,2"); j.reset(); CHECK_EQ(rest(j), "2,2 2,3 3,1 6,2 6,3 end");
    j.reset(); CHECK_EQ(rest(j), "2,2 2,3 3,1 6,2 6,3 end");
}
TEST(an_error_of_either_source_is_not_the_end)
{
    table<order> o(ORDERS, 3); table<customer> c(CUSTOMERS); nested_join j(o, c);
    CHECK_EQ(rest(j), "1,2 2,2 error");
    table<order> all(ORDERS); table<customer> bad(CUSTOMERS, 2); nested_join k(all, bad);
    CHECK(rest(k).ends_with("error"));
    table<customer> worse(CUSTOMERS, 1); all.reset(); nested_join l(all, worse);
    CHECK_EQ(ask(l), "error");
}
}
