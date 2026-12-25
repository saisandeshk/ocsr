#define main your_main
#include YOURS
#undef main
#include "check.h"
#include <algorithm>
#include <map>

namespace tests { /* so that no name here gets in the way of yours */
using orders = std::vector<order>; using customers = std::vector<customer>;
static const orders ORDERS = { { 1, 7 }, { 2, 7 }, { 3, 8 }, { 4, 9 }, { 5, 10 }, { 6, 7 } };
static const customers CUSTOMERS = { { 7, 2 }, { 8, 1 }, { 9, 2 } };
/* Groups and matches as text: "1:1 2:3 from 2,2 3,1 4,2 6,2". */
static std::string shown(const result &r)
{
    std::vector<std::pair<int, int>> all; for (match m : r.matches) all.push_back({ m.order, m.segment }); std::ranges::sort(all);
    std::ostringstream o; for (group g : r.groups) o << g.segment << ':' << g.count << ' '; o << "from";
    for (auto [id, segment] : all) o << ' ' << id << ',' << segment; return o.str();
}
/* The same, by comparing everything with everything. */
static std::string wanted(const orders &o, const customers &c, int minimum)
{
    result r; std::map<int, int> count;
    for (order one : o) for (customer who : c) if (one.id >= minimum && one.customer == who.id) { r.matches.push_back({ one.id, who.segment }); count[who.segment]++; }
    for (auto [segment, n] : count) r.groups.push_back({ std::uint16_t(segment), std::uint64_t(n) });
    return shown(r);
}
static void all_plans_agree(const orders &o, const customers &c, int minimum)
{
    std::string want = wanted(o, c, minimum); std::uint16_t from = std::uint16_t(minimum);
    CHECK_EQ(shown(nested_plan(o, c, from)), want); CHECK_EQ(shown(hash_plan(o, c, from)), want);
    auto indexed = index_plan(o, c, from); CHECK(indexed.has_value()); CHECK_EQ(shown(*indexed), want);
}

TEST(nested_loops_compare_every_pair)
{
    result r = nested_plan(ORDERS, CUSTOMERS, 2);
    CHECK_EQ(shown(r), "1:1 2:3 from 2,2 3,1 4,2 6,2"); CHECK_EQ(r.comparisons, 15u);
}
TEST(the_hash_join_builds_once_and_probes_for_each_order)
{
    result r = hash_plan(ORDERS, CUSTOMERS, 2);
    CHECK_EQ(shown(r), "1:1 2:3 from 2,2 3,1 4,2 6,2"); CHECK_EQ(r.built, 3u); CHECK_EQ(r.probes, 5u);
}
TEST(the_index_is_asked_once_for_each_order)
{
    auto r = index_plan(ORDERS, CUSTOMERS, 2); CHECK(r.has_value());
    CHECK_EQ(shown(*r), "1:1 2:3 from 2,2 3,1 4,2 6,2"); CHECK_EQ(r->pages, 5u);
}
TEST(orders_that_do_not_pass_cost_nothing)
{
    CHECK_EQ(nested_plan(ORDERS, CUSTOMERS, 6).comparisons, 3u); CHECK_EQ(hash_plan(ORDERS, CUSTOMERS, 6).probes, 1u);
    auto r = index_plan(ORDERS, CUSTOMERS, 6); CHECK(r.has_value()); CHECK_EQ(r->pages, 1u);
}
TEST(the_plans_agree_for_every_minimum)
{
    for (int minimum = 0; minimum <= 8; minimum++) all_plans_agree(ORDERS, CUSTOMERS, minimum);
}
TEST(the_plans_agree_on_empty_tables)
{
    all_plans_agree({}, CUSTOMERS, 0); all_plans_agree(ORDERS, {}, 0); all_plans_agree({}, {}, 0);
}
TEST(the_plans_agree_when_nothing_matches)
{
    all_plans_agree({ { 1, 1 }, { 2, 6 }, { 3, 10 } }, CUSTOMERS, 0);
}
TEST(the_plans_agree_when_all_orders_match_one_customer)
{
    all_plans_agree({ { 1, 8 }, { 2, 8 }, { 3, 8 }, { 4, 8 } }, CUSTOMERS, 0);
}
TEST(the_tables_do_not_have_to_be_sorted)
{
    all_plans_agree({ { 9, 300 }, { 2, 7 }, { 5, 65535 }, { 1, 0 }, { 8, 7 } }, { { 300, 5 }, { 7, 65535 }, { 65535, 0 }, { 0, 5 }, { 12, 1 }, { 9, 9 } }, 2);
}
TEST(the_plans_agree_on_larger_tables)
{
    orders o; customers c; unsigned seed = 3; auto dice = [&](unsigned n) { seed = seed * 1103515245 + 12345; return std::uint16_t((seed >> 16) % n); };
    for (int i = 0; i < 700; i++) c.push_back({ std::uint16_t(i * 577 % 701 * 3), dice(9) }); /* each ID once, in no order */
    for (int i = 0; i < 1500; i++) o.push_back({ dice(2000), dice(2100) });
    for (int minimum : { 0, 1000, 1990 }) all_plans_agree(o, c, minimum);
}
TEST(a_lookup_does_not_read_the_whole_index)
{
    customers c; for (int i = 0; i < 1000; i++) c.push_back({ std::uint16_t(i), 1 });
    auto r = index_plan({ { 1, 500 } }, c, 0); CHECK(r.has_value()); CHECK_EQ(shown(*r), "1:1 from 1,1"); CHECK(r->pages >= 1); CHECK(r->pages <= 10);
}
TEST(two_customers_with_one_ID_are_refused_by_the_index_only)
{
    for (const customers &c : { customers{ { 7, 2 }, { 8, 1 }, { 7, 3 } }, customers{ { 7, 2 }, { 7, 2 } } }) {
        CHECK(!index_plan(ORDERS, c, 0));
        CHECK_EQ(shown(nested_plan(ORDERS, c, 0)), wanted(ORDERS, c, 0)); CHECK_EQ(shown(hash_plan(ORDERS, c, 0)), wanted(ORDERS, c, 0));
    }
}
}
