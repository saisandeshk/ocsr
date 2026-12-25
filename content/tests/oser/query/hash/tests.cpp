#define main your_main
#include YOURS
#undef main
#include "check.h"
#include <algorithm>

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
static std::size_t itself(std::uint16_t key) { return key; }
static std::size_t always_one(std::uint16_t) { return 1; }
static std::size_t huge(std::uint16_t key) { return SIZE_MAX - key; }
/* All rows, sorted, and how it ended. */
static std::string sorted(source<match> &s)
{
    std::vector<std::string> rows; std::string all, one;
    while ((one = ask(s)) != "end" && one != "error" && rows.size() < 100) rows.push_back(one);
    std::ranges::sort(rows);
    for (auto &r : rows) all += r + " ";
    return all + one;
}

TEST(an_order_meets_its_customer)
{
    table<order> o({ { 3, 8 } }); table<customer> c(CUSTOMERS); hash_join j(o, c, itself);
    CHECK_EQ(rest(j), "3,1 end"); CHECK_EQ(ask(j), "end"); CHECK_EQ(ask(j), "end");
}
TEST(an_order_without_a_customer_gives_no_row)
{
    table<order> o({ { 5, 10 }, { 3, 8 } }); table<customer> c(CUSTOMERS); hash_join j(o, c, itself);
    CHECK_EQ(rest(j), "3,1 end");
}
TEST(the_example_of_the_exercise)
{
    table<order> o(LATER); table<customer> c(CUSTOMERS); hash_join j(o, c, itself);
    CHECK_EQ(rest(j), "2,2 3,1 4,2 6,2 end");
    CHECK_EQ(j.built(), 3u); CHECK_EQ(j.probes(), 5u); CHECK_EQ(j.emitted(), 4u);
}
TEST(all_keys_in_one_bucket_stay_apart)
{
    table<order> o(LATER); table<customer> c(CUSTOMERS); hash_join j(o, c, always_one);
    CHECK_EQ(rest(j), "2,2 3,1 4,2 6,2 end");
    CHECK_EQ(j.built(), 3u); CHECK_EQ(j.probes(), 5u); CHECK_EQ(j.emitted(), 4u);
}
TEST(one_bucket_costs_more_comparisons)
{
    std::vector<customer> many; for (std::uint16_t i = 0; i < 64; i++) many.push_back({ i, i });
    std::vector<order> few; for (std::uint16_t i = 0; i < 10; i++) few.push_back({ i, std::uint16_t(200 + i) });
    table<order> o(few); table<customer> c(many); hash_join poor(o, c, always_one);
    CHECK_EQ(rest(poor), "end"); CHECK_EQ(poor.comparisons(), 640u);
    o.reset(); c.reset(); hash_join good(o, c, itself);
    CHECK_EQ(rest(good), "end"); CHECK(good.comparisons() < 640);
}
TEST(any_number_is_a_good_hash)
{
    table<order> o(LATER); table<customer> c(CUSTOMERS); hash_join j(o, c, huge);
    CHECK_EQ(rest(j), "2,2 3,1 4,2 6,2 end");
}
TEST(two_orders_and_three_customers_with_one_key_give_six_rows)
{
    for (auto hash : { itself, always_one }) {
        table<order> o({ { 1, 7 }, { 2, 7 } }); table<customer> c({ { 7, 4 }, { 8, 1 }, { 7, 5 }, { 7, 6 } }); hash_join j(o, c, hash);
        CHECK_EQ(sorted(j), "1,4 1,5 1,6 2,4 2,5 2,6 end");
        CHECK_EQ(j.built(), 4u); CHECK_EQ(j.probes(), 2u); CHECK_EQ(j.emitted(), 6u);
    }
}
TEST(rows_that_look_the_same_are_all_there)
{
    table<order> o({ { 1, 7 }, { 1, 7 } }); table<customer> c({ { 7, 4 }, { 7, 4 } }); hash_join j(o, c, itself);
    CHECK_EQ(sorted(j), "1,4 1,4 1,4 1,4 end");
}
TEST(it_reads_all_customers_first_and_then_one_order_at_a_time)
{
    table<order> o(LATER); table<customer> c(CUSTOMERS); hash_join j(o, c, itself);
    CHECK_EQ(ask(j), "2,2"); CHECK_EQ(j.built(), 3u); CHECK_EQ(o.requests, 1); CHECK_EQ(j.probes(), 1u);
    int once = c.requests;
    CHECK_EQ(ask(j), "3,1"); CHECK_EQ(o.requests, 2); CHECK_EQ(j.probes(), 2u); CHECK_EQ(j.emitted(), 2u);
    CHECK_EQ(rest(j), "4,2 6,2 end"); CHECK_EQ(c.requests, once);
}
TEST(without_orders_or_without_customers_there_are_no_rows)
{
    table<order> o(ORDERS), no_orders({}); table<customer> c(CUSTOMERS), no_customers({});
    hash_join a(no_orders, c, itself), b(o, no_customers, itself);
    CHECK_EQ(ask(a), "end"); CHECK_EQ(ask(a), "end");
    CHECK_EQ(ask(b), "end"); CHECK_EQ(ask(b), "end");
}
TEST(reset_begins_again_from_the_middle_and_from_the_end)
{
    table<order> o(LATER); table<customer> c({ { 7, 2 }, { 7, 3 }, { 8, 1 } }); hash_join j(o, c, itself);
    ask(j); j.reset(); CHECK_EQ(sorted(j), "2,2 2,3 3,1 6,2 6,3 end");
    j.reset(); CHECK_EQ(sorted(j), "2,2 2,3 3,1 6,2 6,3 end");
}
TEST(an_error_of_either_source_is_not_the_end)
{
    table<order> o(ORDERS, 3); table<customer> c(CUSTOMERS); hash_join j(o, c, itself);
    CHECK_EQ(rest(j), "1,2 2,2 error");
    table<order> all(ORDERS); table<customer> bad(CUSTOMERS, 3); hash_join k(all, bad, itself);
    CHECK_EQ(ask(k), "error");
}
TEST(it_agrees_with_a_comparison_of_all_pairs)
{
    unsigned seed = 1; auto dice = [&](unsigned n) { seed = seed * 1103515245 + 12345; return std::uint16_t((seed >> 16) % n); };
    std::vector<order> orders; std::vector<customer> customers; std::vector<std::pair<int, int>> want, got;
    for (std::uint16_t i = 0; i < 1000; i++) orders.push_back({ i, dice(300) });
    for (int i = 0; i < 400; i++) customers.push_back({ dice(300), std::uint16_t(i) });
    for (auto &o : orders) for (auto &c : customers) if (o.customer == c.id) want.push_back({ o.id, c.segment });
    table<order> o(orders); table<customer> c(customers); hash_join j(o, c, [](std::uint16_t key) -> std::size_t { return key % 7; });
    for (match m; j.next(m) == step::row && got.size() <= want.size();) got.push_back({ m.order, m.segment });
    std::ranges::sort(got); std::ranges::sort(want);
    CHECK_EQ(got.size(), want.size()); CHECK(got == want);
}
}
