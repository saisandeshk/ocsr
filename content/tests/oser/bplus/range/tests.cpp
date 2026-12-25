#define main your_main
#include YOURS
#undef main
#include "check.h"

namespace tests { /* so that no name here gets in the way of yours */
/* Pages as the exercise describes them: a kind, a link, and up to four pairs of numbers. */
using pairs = std::vector<std::pair<int, int>>;
static page made(int kind, int link, const pairs &slots)
{
    page p{}; std::size_t at = 0;
    auto two = [&](int n) { p[at++] = std::uint8_t(n); p[at++] = std::uint8_t(n >> 8); };
    p[at++] = std::uint8_t(kind); p[at++] = std::uint8_t(slots.size()); two(link);
    for (auto [a, b] : slots) { two(a); two(b); }
    return p;
}
static page a_leaf(int next, const pairs &records) { return made(1, next, records); }
static page above(int first, const pairs &separators) { return made(2, first, separators); }
/* The keys in a range, or "nothing". Each value has to be ten times its key. */
static std::string keys(disk &d, int root, std::uint32_t lo, std::uint32_t hi)
{
    auto some = range(d, std::uint16_t(root), lo, hi);
    if (!some) return "nothing";
    std::string all; for (record r : *some) { all += (all.empty() ? "" : " ") + std::to_string(r.key); CHECK_EQ(r.value, std::uint16_t(r.key * 10)); }
    return all;
}
/* 1 2 3 | 4 5 6 | 7 8 9 below 4 and 7, and the root is page 3. */
static disk nine()
{
    auto three = [](int next, int k) { return a_leaf(next, { { k, k * 10 }, { k + 1, k * 10 + 10 }, { k + 2, k * 10 + 20 } }); };
    return { { three(1, 1), three(2, 4), three(no_page, 7), above(0, { { 4, 1 }, { 7, 2 } }) } };
}
/* 2 4 | 6 8 | 11 13, with gaps between the keys. */
static disk gaps() { return { { a_leaf(1, { { 2, 20 }, { 4, 40 } }), a_leaf(2, { { 6, 60 }, { 8, 80 } }), a_leaf(no_page, { { 11, 110 }, { 13, 130 } }), above(0, { { 6, 1 }, { 11, 2 } }) } }; }

TEST(a_range_within_one_leaf)
{
    disk d = nine();
    CHECK_EQ(keys(d, 3, 1, 3), "1 2"); CHECK_EQ(keys(d, 3, 5, 6), "5"); CHECK_EQ(keys(d, 3, 8, 9), "8");
}
TEST(a_range_goes_on_in_the_next_leaves)
{
    disk d = nine();
    CHECK_EQ(keys(d, 3, 3, 7), "3 4 5 6"); CHECK_EQ(keys(d, 3, 2, 9), "2 3 4 5 6 7 8");
}
TEST(the_lower_bound_is_in_and_the_upper_one_is_not)
{
    disk d = gaps();
    CHECK_EQ(keys(d, 3, 4, 11), "4 6 8"); CHECK_EQ(keys(d, 3, 5, 12), "6 8 11");
}
TEST(all_keys)
{
    disk d = nine(); CHECK_EQ(keys(d, 3, 0, 65536), "1 2 3 4 5 6 7 8 9"); CHECK_EQ(keys(d, 3, 0, 10), "1 2 3 4 5 6 7 8 9");
}
TEST(a_lower_bound_behind_the_last_key_of_its_leaf)
{
    disk d = gaps();
    CHECK_EQ(keys(d, 3, 5, 9), "6 8"); CHECK_EQ(keys(d, 3, 9, 12), "11"); CHECK_EQ(keys(d, 3, 9, 10), "");
}
TEST(outside_of_all_keys_there_is_nothing_to_find)
{
    disk d = gaps();
    CHECK_EQ(keys(d, 3, 0, 2), ""); CHECK_EQ(keys(d, 3, 14, 100), ""); CHECK_EQ(keys(d, 3, 65535, 65536), "");
}
TEST(equal_bounds_are_an_empty_range_and_reversed_ones_are_refused)
{
    disk d = nine();
    CHECK_EQ(keys(d, 3, 7, 7), ""); CHECK_EQ(keys(d, 3, 0, 0), "");
    CHECK_EQ(keys(d, 3, 7, 6), "nothing"); CHECK_EQ(keys(d, 3, 65536, 3), "nothing");
}
TEST(the_largest_key_can_be_reached)
{
    disk d{ { a_leaf(1, { { 0, 0 }, { 1, 10 } }), a_leaf(no_page, { { 65534, std::uint16_t(655340) }, { 65535, std::uint16_t(655350) } }), above(0, { { 65534, 1 } }) } };
    CHECK_EQ(keys(d, 2, 65535, 65536), "65535"); CHECK_EQ(keys(d, 2, 0, 65536), "0 1 65534 65535"); CHECK_EQ(keys(d, 2, 1, 65535), "1 65534");
    CHECK_EQ(keys(d, 2, 65536, 65536), "");
}
TEST(it_reads_the_way_down_and_then_only_leaves)
{
    disk d = nine(); keys(d, 3, 3, 7); CHECK(d.reads <= 4); /* a cursor that knows more can do with three */
    d.reads = 0; keys(d, 3, 4, 6); CHECK_EQ(d.reads, 2u);
    d.reads = 0; keys(d, 3, 8, 65536); CHECK_EQ(d.reads, 2u);
}
TEST(a_root_that_is_a_leaf)
{
    disk d{ { a_leaf(no_page, { { 3, 30 }, { 5, 50 } }) } };
    CHECK_EQ(keys(d, 0, 3, 5), "3"); CHECK_EQ(keys(d, 0, 0, 65536), "3 5"); CHECK_EQ(keys(d, 0, 6, 9), "");
    disk empty{ { a_leaf(no_page, {}) } }; CHECK_EQ(keys(empty, 0, 0, 65536), "");
}
TEST(it_follows_the_links_not_the_page_numbers)
{
    disk d{ { a_leaf(no_page, { { 7, 70 }, { 8, 80 } }), above(3, { { 4, 2 }, { 7, 0 } }), a_leaf(0, { { 4, 40 }, { 5, 50 } }), a_leaf(2, { { 1, 10 }, { 2, 20 } }) } };
    CHECK_EQ(keys(d, 1, 2, 8), "2 4 5 7");
}
TEST(a_link_to_something_else_is_broken)
{
    disk d = nine(); d.pages[0][2] = 3; CHECK_EQ(keys(d, 3, 1, 9), "nothing"); CHECK_EQ(keys(d, 3, 4, 9), "4 5 6 7 8");
    d = nine(); d.pages[1][2] = 4; CHECK_EQ(keys(d, 3, 1, 9), "nothing");
    d = nine(); CHECK_EQ(keys(d, 4, 1, 9), "nothing");
}
TEST_WITHIN(links_that_go_in_a_circle_come_to_an_end, 1)
{
    disk d = nine(); d.pages[2] = a_leaf(0, { { 7, 70 }, { 8, 80 }, { 9, 90 } });
    CHECK_EQ(keys(d, 3, 2, 65536), "nothing"); CHECK(d.reads < 20);
    d = nine(); d.pages[1] = a_leaf(1, { { 4, 40 }, { 5, 50 }, { 6, 60 } }); CHECK_EQ(keys(d, 3, 2, 65536), "nothing");
}
}
