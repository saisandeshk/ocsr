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
struct tree { std::vector<page> pages; int root; };
/* An index with the keys 1 to n, each with twice its key as the value: leaves first, then each level, the root last. */
static tree up_to(int n)
{
    auto sizes = [](int things, int most) { int count = std::max(1, (things + most - 1) / most); std::vector<int> s(count, things / count); for (int i = 0; i < things % count; i++) s[i]++; return s; };
    tree t; std::vector<std::pair<int, int>> level; /* the smallest key and the page */
    auto leaves = sizes(n, 4); int key = 1;
    for (std::size_t i = 0; i < leaves.size(); i++) {
        pairs some; level.push_back({ key, int(i) }); for (int k = 0; k < leaves[i]; k++, key++) some.push_back({ key, 2 * key });
        t.pages.push_back(a_leaf(i + 1 < leaves.size() ? int(i) + 1 : no_page, some));
    }
    while (level.size() > 1) {
        std::vector<std::pair<int, int>> next; std::size_t at = 0;
        for (int size : sizes(int(level.size()), 5)) {
            pairs rest(level.begin() + at + 1, level.begin() + at + size); next.push_back({ level[at].first, int(t.pages.size()) });
            t.pages.push_back(above(level[at].second, rest)); at += size;
        }
        level = next;
    }
    t.root = level[0].second; return t;
}
static bool opens(const tree &t) { return bplus_index::open(t.pages, std::uint16_t(t.root)).has_value(); }
static void refused(const tree &t, const char *what) { check_true(!opens(t), ("open refuses this: " + std::string(what)).c_str(), __LINE__); }
/* A number of two bytes somewhere on a page: 2 is the link, 4 the first key or separator, 6 what belongs to it, 8 the next key. */
static void put_at(tree &t, int page, int at, int value) { t.pages[page][at] = std::uint8_t(value); t.pages[page][at + 1] = std::uint8_t(value >> 8); }
static std::string keys(const std::vector<record> &some)
{
    std::string all; for (record r : some) { all += (all.empty() ? "" : " ") + std::to_string(r.key); CHECK_EQ(r.value, 2 * r.key); } return all;
}

TEST(an_index_with_twenty_one_records_answers)
{
    tree t = up_to(21); CHECK_EQ(t.pages.size(), 9u);
    auto index = bplus_index::open(t.pages, 8); CHECK(index.has_value());
    CHECK_EQ(index->find(13).value_or(0), 26); CHECK_EQ(index->find(21).value_or(0), 42);
    CHECK(!index->find(0)); CHECK(!index->find(22));
    CHECK_EQ(keys(index->range(19, 22)), "19 20 21"); CHECK_EQ(keys(index->range(5, 5)), ""); CHECK_EQ(keys(index->range(9, 5)), "");
}
TEST(every_size_up_to_a_hundred)
{
    for (int n = 0; n <= 100; n++) {
        tree t = up_to(n); auto index = bplus_index::open(t.pages, std::uint16_t(t.root)); CHECK(index.has_value());
        for (int key = 0; key <= n + 1; key++) CHECK_EQ(index->find(std::uint16_t(key)).value_or(0), key >= 1 && key <= n ? 2 * key : 0);
        for (int lo = 0; lo <= n + 1; lo += 7) for (int hi = lo; hi <= n + 2; hi += 5) {
            std::vector<record> got = index->range(std::uint32_t(lo), std::uint32_t(hi)); std::size_t at = 0;
            for (int key = 1; key <= n; key++) if (lo <= key && key < hi) { CHECK(at < got.size()); CHECK_EQ(int(got[at++].key), key); }
            CHECK_EQ(got.size(), at);
        }
    }
}
TEST(an_index_that_is_packed_in_another_way_is_valid_too)
{
    /* The root comes first, the leaves from right to left, and the keys have gaps. */
    CHECK(opens({ { above(3, { { 8, 2 }, { 20, 1 } }), a_leaf(no_page, { { 20, 0 }, { 700, 0 }, { 65535, 0 } }), a_leaf(1, { { 8, 0 }, { 9, 0 } }), a_leaf(2, { { 0, 0 }, { 1, 0 }, { 3, 0 }, { 5, 0 } }) }, 0 }));
}
TEST(a_lookup_asks_for_one_page_of_each_level)
{
    tree t = up_to(21); auto index = bplus_index::open(t.pages, 8); CHECK(index.has_value());
    CHECK_EQ(index->requests(), 0u); index->find(13); CHECK_EQ(index->requests(), 3u); index->find(99); CHECK_EQ(index->requests(), 6u);
}
TEST(there_has_to_be_a_root)
{
    refused({ {}, 0 }, "no pages at all");
    tree t = up_to(9); t.root = 4; refused(t, "a root behind the last page"); t.root = no_page; refused(t, "the end marker as the root");
}
TEST(a_page_that_is_not_valid)
{
    tree t = up_to(9); t.pages[1][0] = 0; refused(t, "a page of kind 0");
    t = up_to(9); t.pages[1][1] = 5; refused(t, "a leaf that counts five records");
    t = up_to(9); put_at(t, 1, 8, 4); refused(t, "a leaf with the keys 4 4 6");
    t = up_to(9); put_at(t, 3, 10, 9); refused(t, "a child behind the last page");
}
TEST(a_separator_is_the_smallest_key_on_its_right)
{
    tree t = up_to(9); put_at(t, 3, 4, 3); refused(t, "[1 2 3] 3 [4 5 6] 7 [7 8 9]");
    t = up_to(9); put_at(t, 3, 4, 5); refused(t, "[1 2 3] 5 [4 5 6] 7 [7 8 9]");
    t = up_to(9); put_at(t, 3, 8, 6); refused(t, "[1 2 3] 4 [4 5 6] 6 [7 8 9]");
    t = up_to(21); put_at(t, 8, 4, 12); refused(t, "21 records with 12 instead of 13 in the root");
    t = up_to(21); put_at(t, 8, 4, 14); refused(t, "21 records with 14 instead of 13 in the root");
    t = up_to(21); put_at(t, 7, 4, 15); refused(t, "21 records with 15 instead of 16 below the root");
}
TEST(a_key_belongs_between_its_separators)
{
    tree t = up_to(9); put_at(t, 0, 12, 5); refused(t, "[1 2 5] 4 [4 5 6] 7 [7 8 9]");
    t = up_to(9); put_at(t, 1, 12, 7); refused(t, "[1 2 3] 4 [4 5 7] 7 [7 8 9]");
    t = up_to(21); put_at(t, 2, 16, 14); refused(t, "([1 2 3 4] 5 [5 6 7 8] 9 [9 10 11 14]) 13 ([13 14 15] ...");
}
TEST(the_links_lead_from_leaf_to_leaf_and_end_there)
{
    tree t = up_to(9); put_at(t, 0, 2, 2); refused(t, "a link that leaves out a leaf");
    t = up_to(9); put_at(t, 1, 2, no_page); refused(t, "an end marker before the last leaf");
    t = up_to(9); put_at(t, 2, 2, 0); refused(t, "a link from the last leaf to the first");
    t = up_to(9); put_at(t, 0, 2, 3); refused(t, "a link from a leaf to the root");
    t = up_to(21); put_at(t, 2, 2, no_page); refused(t, "an end marker in the last leaf of a subtree");
    t = up_to(3); put_at(t, 0, 2, 0); refused(t, "a link from the only leaf to itself");
}
TEST(only_the_root_may_have_less_than_two_records_or_three_children)
{
    CHECK(opens({ { a_leaf(no_page, { { 1, 2 } }) }, 0 }));
    refused({ { a_leaf(1, { { 1, 2 } }), a_leaf(no_page, { { 2, 4 }, { 3, 6 } }), above(0, { { 2, 1 } }) }, 2 }, "[1] 2 [2 3]");
    refused({ { a_leaf(1, { { 1, 2 }, { 2, 4 } }), a_leaf(2, { { 3, 6 }, { 4, 8 } }), a_leaf(3, { { 5, 10 }, { 6, 12 } }), a_leaf(4, { { 7, 14 }, { 8, 16 } }), a_leaf(no_page, { { 9, 18 }, { 10, 20 } }),
                above(0, { { 3, 1 } }), above(2, { { 7, 3 }, { 9, 4 } }), above(5, { { 5, 6 } }) }, 7 }, "([1 2] 3 [3 4]) 5 ([5 6] 7 [7 8] 9 [9 10])");
}
TEST(all_leaves_have_the_same_depth)
{
    refused({ { a_leaf(1, { { 1, 2 }, { 2, 4 } }), a_leaf(2, { { 3, 6 }, { 4, 8 } }), a_leaf(3, { { 5, 10 }, { 6, 12 } }), a_leaf(no_page, { { 7, 14 }, { 8, 16 } }),
                above(1, { { 5, 2 }, { 7, 3 } }), above(0, { { 3, 4 } }) }, 5 }, "[1 2] 3 ([3 4] 5 [5 6] 7 [7 8])");
}
TEST(every_page_belongs_to_the_tree)
{
    tree t = up_to(9); t.pages.push_back(a_leaf(no_page, { { 10, 20 }, { 11, 22 } })); refused(t, "a leaf that no page points to");
    t = up_to(21); t.root = 6; refused(t, "a subtree as the root, and the rest of the pages");
}
TEST_WITHIN(no_page_belongs_to_it_twice, 1)
{
    refused({ { a_leaf(no_page, { { 1, 2 }, { 2, 4 } }), above(0, { { 1, 0 } }) }, 1 }, "a leaf that is the first child and the second");
    tree t = up_to(21); put_at(t, 7, 2, 8); refused(t, "a child that is the root");
    refused({ { above(0, { { 1, 0 } }) }, 0 }, "a root that is its own child");
}
}
