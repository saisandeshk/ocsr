#define main your_main
#include YOURS
#undef main
#include "check.h"
#include <algorithm>
#include <random>

namespace tests {

TEST(at_first_everyone_is_alone)
{
    Groups g(3);
    CHECK_EQ(g.count(), 3u);
    CHECK(!g.connected(0, 1));
    CHECK(!g.connected(1, 2));
    CHECK(g.connected(2, 2));
}
TEST(a_link_makes_one_group_out_of_two)
{
    Groups g(4);
    CHECK(g.link(0, 1));
    CHECK_EQ(g.count(), 3u);
    CHECK(g.connected(0, 1));
    CHECK(g.connected(1, 0));
    CHECK(!g.connected(1, 2));
}
TEST(the_example_of_the_exercise)
{
    enum { A, B, C, D };
    Groups g(4);
    g.link(A, B);
    g.link(C, D);
    CHECK_EQ(g.count(), 2u);
    CHECK(!g.connected(A, D));
    CHECK(g.link(B, C));
    CHECK_EQ(g.count(), 1u);
    CHECK(g.connected(A, D));
    CHECK(!g.link(A, B));
    CHECK_EQ(g.count(), 1u);
}
TEST(a_link_inside_a_group_changes_nothing)
{
    Groups g(4);
    g.link(0, 1);
    g.link(1, 2);
    CHECK(!g.link(2, 0)); /* a cycle */
    CHECK(!g.link(1, 0));
    CHECK(!g.link(3, 3));
    CHECK_EQ(g.count(), 2u);
    CHECK(!g.connected(3, 0));
}
TEST(a_link_between_any_two_members_joins_everyone)
{
    /* Two groups of four. Whoever is linked, all eight belong together afterwards. */
    for (std::size_t a = 0; a < 4; a++)
        for (std::size_t b = 4; b < 8; b++) {
            Groups g(8);
            for (std::size_t i : {0u, 1u, 2u, 4u, 5u, 6u})
                g.link(i, i + 1);
            CHECK_EQ(g.count(), 2u);
            CHECK(g.link(a, b));
            CHECK_EQ(g.count(), 1u);
            for (std::size_t i = 0; i < 8; i++)
                CHECK(g.connected(0, i));
        }
}
TEST(the_last_host_belongs_to_it)
{
    Groups g(1000);
    CHECK(g.link(0, 999));
    CHECK(g.connected(999, 0));
    CHECK_EQ(g.count(), 999u);
}
/* Beside it stands a list with the group of each host, in which every link renames a whole group. */
TEST(after_every_link_all_answers_are_right)
{
    std::mt19937 dice(7);
    for (int round = 0; round < 30; round++) {
        constexpr std::size_t size = 14;
        Groups g(size);
        std::size_t group[size], count = size;
        for (std::size_t i = 0; i < size; i++)
            group[i] = i;
        for (int i = 0; i < 25; i++) {
            std::size_t a = dice() % size, b = dice() % size, from = group[a], to = group[b];
            CHECK_EQ(g.link(a, b), from != to);
            count -= from != to;
            std::ranges::replace(group, from, to);
            CHECK_EQ(g.count(), count);
            for (std::size_t x = 0; x < size; x++)
                for (std::size_t y = 0; y < size; y++)
                    CHECK_EQ(g.connected(x, y), group[x] == group[y]);
        }
    }
}
TEST_WITHIN(the_worst_order_of_links_is_no_problem, 2)
{
    /* One root after another is hung below the next, and the lowest host always asks for its root. */
    constexpr std::size_t size = 60001;
    Groups down(size), up(size);
    for (std::size_t i = 1; i < size; i++) {
        down.link(0, i);
        up.link(i, 0);
    }
    CHECK_EQ(down.count(), 1u);
    CHECK_EQ(up.count(), 1u);
    CHECK(down.connected(0, size - 1));
    CHECK(up.connected(0, size - 1));
}

} // namespace tests
