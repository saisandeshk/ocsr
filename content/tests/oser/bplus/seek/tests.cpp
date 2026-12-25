#define main your_main
#include YOURS
#undef main
#include "check.h"
#include "heap.h"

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
static std::string decoded(const page &p, std::size_t pages, std::size_t size = 20)
{
    auto *at = static_cast<const std::uint8_t *>(at_the_edge(p.data(), size)); /* reading further crashes */
    auto in = decode_internal({ at, size }, pages);
    if (!in) return "nothing";
    std::ostringstream o; o << in->first; for (separator s : in->rest) o << " (" << s.key << ") " << s.child; return o.str();
}
/* The value of a key, or why there is none. */
static std::string value_of(disk &d, int root, int key)
{
    std::uint16_t value = 12345;
    switch (find(d, std::uint16_t(root), std::uint16_t(key), value)) {
    case outcome::found: return std::to_string(value);
    case outcome::missing: return "missing";
    case outcome::broken: return "broken";
    }
    return "something else";
}
/* The tree of the exercise: 2 4 | 6 8 | 11 13 below 6 and 11. Each value is ten times its key. */
static disk small() { return { { a_leaf(1, { { 2, 20 }, { 4, 40 } }), a_leaf(2, { { 6, 60 }, { 8, 80 } }), a_leaf(no_page, { { 11, 110 }, { 13, 130 } }), above(0, { { 6, 1 }, { 11, 2 } }) } }; }
/* Six leaves with the keys 1 to 18, two pages above them, and the root, all mixed up. */
static disk three_levels()
{
    auto three = [](int next, int k) { return a_leaf(next, { { k, k * 10 }, { k + 1, k * 10 + 10 }, { k + 2, k * 10 + 20 } }); };
    return { { above(5, { { 13, 1 }, { 16, 7 } }), three(7, 13), above(4, { { 10, 0 } }), three(5, 7), above(8, { { 4, 6 }, { 7, 3 } }), three(1, 10), three(3, 4), three(no_page, 16), three(6, 1) } };
}

TEST(an_internal_page_byte_by_byte)
{
    page want{ 2, 2, 0, 0, 6, 0, 1, 0, 11, 0, 2, 0 }, got = encode_internal(0, { { 6, 1 }, { 11, 2 } });
    CHECK_MEM(got.data(), want.data(), 20);
    page full{ 2, 4, 2, 1, 1, 0, 9, 0, 0, 1, 8, 0, 1, 1, 7, 0, 255, 255, 6, 0 }; got = encode_internal(258, { { 1, 9 }, { 256, 8 }, { 257, 7 }, { 65535, 6 } });
    CHECK_MEM(got.data(), full.data(), 20);
}
TEST(four_separators_have_five_children)
{
    CHECK_EQ(decoded(above(0, { { 5, 1 }, { 9, 2 }, { 256, 3 }, { 65535, 4 } }), 5), "0 (5) 1 (9) 2 (256) 3 (65535) 4");
    CHECK_EQ(decoded(above(3, { { 5, 1 } }), 5), "3 (5) 1");
}
TEST(an_internal_page_that_is_not_valid_is_refused)
{
    page five = above(0, { { 5, 1 }, { 9, 2 }, { 11, 3 }, { 13, 4 } }); five[1] = 5;
    CHECK_EQ(decoded(five, 9), "nothing");
    CHECK_EQ(decoded(above(0, {}), 9), "nothing");
    CHECK_EQ(decoded(a_leaf(0, { { 5, 1 } }), 9), "nothing");
    CHECK_EQ(decoded(above(0, { { 5, 1 }, { 5, 2 } }), 9), "nothing");
    CHECK_EQ(decoded(above(0, { { 6, 1 }, { 5, 2 } }), 9), "nothing");
    CHECK_EQ(decoded(above(0, { { 5, 1 } }), 9, 19), "nothing");
    CHECK_EQ(decoded(above(0, { { 5, 1 } }), 9, 0), "nothing");
}
TEST(every_child_is_a_page_that_exists)
{
    page p = above(3, { { 5, 1 }, { 9, 2 } });
    CHECK_EQ(decoded(p, 4), "3 (5) 1 (9) 2"); CHECK_EQ(decoded(p, 3), "nothing");
    CHECK_EQ(decoded(above(0, { { 5, 1 }, { 9, 4 } }), 4), "nothing");
    CHECK_EQ(decoded(above(0, { { 5, no_page } }), 4), "nothing");
}
TEST(a_root_that_is_a_leaf)
{
    disk d{ { a_leaf(no_page, { { 3, 30 }, { 5, 50 } }) } };
    CHECK_EQ(value_of(d, 0, 3), "30"); CHECK_EQ(value_of(d, 0, 5), "50"); CHECK_EQ(d.reads, 2u);
    CHECK_EQ(value_of(d, 0, 4), "missing"); CHECK_EQ(value_of(d, 0, 6), "missing");
    disk empty{ { a_leaf(no_page, {}) } }; CHECK_EQ(value_of(empty, 0, 0), "missing");
}
TEST(every_key_is_found_in_its_leaf)
{
    disk d = small();
    for (int key : { 2, 4, 6, 8, 11, 13 }) CHECK_EQ(value_of(d, 3, key), std::to_string(key * 10));
}
TEST(a_key_that_equals_a_separator_is_on_its_right)
{
    disk d = small();
    CHECK_EQ(value_of(d, 3, 6), "60"); CHECK_EQ(value_of(d, 3, 11), "110");
}
TEST(a_key_between_two_others_is_missing)
{
    disk d = small();
    for (int key : { 0, 1, 3, 5, 7, 9, 10, 12, 14, 65535 }) CHECK_EQ(value_of(d, 3, key), "missing");
}
TEST(a_lookup_reads_one_page_of_each_level)
{
    disk d = small(); value_of(d, 3, 6); CHECK_EQ(d.reads, 2u); value_of(d, 3, 5); CHECK_EQ(d.reads, 4u);
    disk e = three_levels(); value_of(e, 2, 12); CHECK_EQ(e.reads, 3u);
}
TEST(the_last_child_of_a_full_page)
{
    disk d{ { above(1, { { 10, 2 }, { 20, 3 }, { 30, 4 }, { 40, 5 } }), a_leaf(2, { { 1, 1 }, { 2, 2 } }), a_leaf(3, { { 10, 3 }, { 11, 4 } }), a_leaf(4, { { 20, 5 }, { 21, 6 } }), a_leaf(5, { { 30, 7 }, { 31, 8 } }), a_leaf(no_page, { { 40, 9 }, { 65535, 10 } }) } };
    CHECK_EQ(value_of(d, 0, 1), "1"); CHECK_EQ(value_of(d, 0, 39), "missing"); CHECK_EQ(value_of(d, 0, 40), "9"); CHECK_EQ(value_of(d, 0, 65535), "10");
}
TEST(three_levels_with_pages_in_any_order)
{
    disk d = three_levels();
    for (int key = 1; key <= 18; key++) CHECK_EQ(value_of(d, 2, key), std::to_string(key * 10));
    CHECK_EQ(value_of(d, 2, 0), "missing"); CHECK_EQ(value_of(d, 2, 19), "missing");
}
TEST(a_way_that_leads_nowhere_is_broken)
{
    disk none; CHECK_EQ(value_of(none, 0, 1), "broken");
    disk d = small(); CHECK_EQ(value_of(d, 4, 6), "broken"); CHECK_EQ(value_of(d, no_page, 6), "broken");
    d.pages[3] = above(0, { { 6, 1 }, { 11, 4 } }); CHECK_EQ(value_of(d, 3, 11), "broken");
    d = small(); d.pages[1][0] = 0; CHECK_EQ(value_of(d, 3, 6), "broken"); CHECK_EQ(value_of(d, 3, 11), "110");
}
TEST_WITHIN(a_way_that_goes_in_a_circle_is_broken, 1)
{
    disk d = small(); d.pages[1] = above(0, { { 7, 3 } });
    CHECK_EQ(value_of(d, 3, 8), "broken");
}
}
