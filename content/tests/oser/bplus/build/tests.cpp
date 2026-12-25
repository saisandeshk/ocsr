#define main your_main
#include YOURS
#undef main
#include "check.h"
#include <algorithm>
#include <functional>
#include <map>

namespace tests { /* so that no name here gets in the way of yours */
static int two(const page &p, int at) { return p[at] | p[at + 1] << 8; }
/* The records with these keys. Each value is the key times three. */
static std::vector<record> with(const std::vector<int> &keys)
{
    std::vector<record> all; for (int k : keys) all.push_back({ std::uint16_t(k), std::uint16_t(3 * k) }); return all;
}
static std::vector<record> up_to(int n)
{
    std::vector<int> keys; for (int k = 1; k <= n; k++) keys.push_back(k); return with(keys);
}
/* A subtree as text: [1 2 3] is a leaf, and ([1 2 3] 4 [4 5]) a page with one separator. */
static std::string drawn(const image &im, int id, int depth = 0)
{
    if (id >= int(im.pages.size()) || depth > 20) return "(no such page: " + std::to_string(id) + ")";
    const page &p = im.pages[id]; std::string all;
    if (p[1] > 4) return "(a page with " + std::to_string(p[1]) + " entries)";
    if (p[0] == 1) { for (int i = 0; i < p[1]; i++) all += (i ? " " : "") + std::to_string(two(p, 4 + 4 * i)); return "[" + all + "]"; }
    if (p[0] != 2) return "(a page of kind " + std::to_string(p[0]) + ")";
    all = drawn(im, two(p, 2), depth + 1);
    for (int i = 0; i < p[1]; i++) all += " " + std::to_string(two(p, 4 + 4 * i)) + " " + drawn(im, two(p, 6 + 4 * i), depth + 1);
    return "(" + all + ")";
}
static std::string tree(const std::vector<record> &records) { auto im = build(records); return im ? drawn(*im, im->root) : "nothing"; }

/* What is seen on a walk through the tree. */
struct walk {
    const image &im; std::vector<int> leaves, seen; std::map<int, std::vector<int>> sizes; /* of the pages, by depth */ int depth_of_leaves = -1; bool even = true;
    walk(const image &im) : im(im), seen(im.pages.size()) { down(im.root, 0); }
    int down(int id, int depth) /* the smallest key below this page */
    {
        CHECK(id < int(im.pages.size())); CHECK(depth < 20); seen[id]++;
        const page &p = im.pages[id]; int n = p[1]; sizes[depth].push_back(n); CHECK(n <= 4);
        if (p[0] == 1) { leaves.push_back(id); if (depth_of_leaves < 0) depth_of_leaves = depth; even &= depth == depth_of_leaves; return n ? two(p, 4) : 0; }
        CHECK_EQ(int(p[0]), 2);
        int smallest = down(two(p, 2), depth + 1);
        for (int i = 0; i < n; i++) { int the_smallest_key_on_its_right = down(two(p, 6 + 4 * i), depth + 1), separator = two(p, 4 + 4 * i); CHECK_EQ(separator, the_smallest_key_on_its_right); }
        return smallest;
    }
};

TEST(no_records_are_one_empty_leaf)
{
    auto im = build({}); CHECK(im.has_value()); CHECK_EQ(im->pages.size(), 1u); CHECK_EQ(int(im->root), 0);
    page want{ 1, 0, 255, 255 }; CHECK_MEM(im->pages[0].data(), want.data(), 20);
}
TEST(up_to_four_records_are_one_leaf)
{
    CHECK_EQ(tree(with({ 7 })), "[7]"); CHECK_EQ(tree(with({ 1, 5, 300, 65535 })), "[1 5 300 65535]");
}
TEST(keys_and_values_are_in_the_leaf)
{
    auto im = build({ { 1, 20 }, { 257, 7 } }); CHECK(im.has_value());
    page want{ 1, 2, 255, 255, 1, 0, 20, 0, 1, 1, 7, 0 }; CHECK_MEM(im->pages[im->root].data(), want.data(), 20);
}
TEST(five_records_need_a_root_above_two_leaves)
{
    CHECK_EQ(tree(with({ 10, 20, 30, 40, 50 })), "([10 20 30] 40 [40 50])");
}
TEST(nine_records_are_spread_evenly)
{
    CHECK_EQ(tree(up_to(9)), "([1 2 3] 4 [4 5 6] 7 [7 8 9])");
}
TEST(the_first_leaves_get_what_is_left_over)
{
    CHECK_EQ(tree(up_to(10)), "([1 2 3 4] 5 [5 6 7] 8 [8 9 10])"); CHECK_EQ(tree(up_to(11)), "([1 2 3 4] 5 [5 6 7 8] 9 [9 10 11])");
}
TEST(the_root_can_have_five_children)
{
    CHECK_EQ(tree(up_to(20)), "([1 2 3 4] 5 [5 6 7 8] 9 [9 10 11 12] 13 [13 14 15 16] 17 [17 18 19 20])");
}
TEST(six_leaves_need_another_level)
{
    CHECK_EQ(tree(up_to(21)), "(([1 2 3 4] 5 [5 6 7 8] 9 [9 10 11 12]) 13 ([13 14 15] 16 [16 17 18] 19 [19 20 21]))");
}
TEST(the_links_lead_from_leaf_to_leaf)
{
    for (int n : { 5, 21, 101 }) {
        auto im = build(up_to(n)); CHECK(im.has_value()); walk w(*im);
        for (std::size_t i = 0; i < w.leaves.size(); i++) CHECK_EQ(two(im->pages[w.leaves[i]], 2), i + 1 < w.leaves.size() ? w.leaves[i + 1] : 65535);
    }
}
TEST(every_number_of_records_gives_a_balanced_tree)
{
    std::vector<int> keys;
    for (int n = 0; n <= 500; n++, keys.push_back(7 * n)) {
        auto im = build(with(keys)); CHECK(im.has_value()); walk w(*im);
        CHECK(w.even); /* all leaves have the same depth */
        for (int times : w.seen) CHECK_EQ(times, 1); /* each page belongs to the tree once */
        std::size_t below = keys.size();
        for (int depth = w.depth_of_leaves; depth >= 0; depth--) {
            auto &sizes = w.sizes[depth]; int most = depth == w.depth_of_leaves ? 4 : 5, more = most - 4;
            CHECK_EQ(sizes.size(), below ? (below + most - 1) / most : 1); /* the fewest pages */
            CHECK(std::ranges::is_sorted(sizes, std::greater())); CHECK(sizes.front() - sizes.back() <= 1);
            std::size_t sum = 0; for (int s : sizes) sum += s + more; CHECK_EQ(sum, below); below = sizes.size();
        }
        CHECK_EQ(below, 1u);
        std::vector<int> found; for (int id : w.leaves) for (int i = 0; i < im->pages[id][1]; i++) { found.push_back(two(im->pages[id], 4 + 4 * i)); CHECK_EQ(two(im->pages[id], 6 + 4 * i), 3 * found.back()); }
        CHECK(found == keys);
    }
}
TEST(all_the_keys_there_are)
{
    std::vector<int> keys; for (int k = 0; k <= 65535; k++) keys.push_back(k);
    auto im = build(with(keys)); CHECK(im.has_value()); walk w(*im);
    CHECK_EQ(w.leaves.size(), 16384u); CHECK(w.even); CHECK_EQ(w.depth_of_leaves, 7);
}
TEST(keys_that_do_not_increase_are_refused)
{
    CHECK_EQ(tree(with({ 1, 2, 2 })), "nothing"); CHECK_EQ(tree(with({ 2, 1 })), "nothing"); CHECK_EQ(tree(with({ 1, 2, 3, 4, 5, 6, 6 })), "nothing");
}
}
