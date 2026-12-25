#define main your_main
#include YOURS
#undef main
#include "check.h"
#include <algorithm>
#include <random>
#include <set>

namespace tests {

using Hosts = std::vector<std::string>;

/* A network from its links, "A-B B-C", and hosts without any, "E". */
static Network network(const std::string &described)
{
    Network n;
    std::istringstream words(described);
    for (std::string word; words >> word;)
        if (std::size_t dash = word.find('-'); dash == std::string::npos)
            n.add_host(word);
        else
            n.add_link(word.substr(0, dash), word.substr(dash + 1));
    return n;
}
static std::string joined(const Hosts &hosts)
{
    std::string s;
    for (const std::string &h : hosts)
        s += (s.empty() ? "" : " ") + h;
    return s;
}
/* The reachable hosts in the order of the alphabet. */
static std::string reachable(const Network &n, const std::string &from)
{
    Hosts all = n.reachable(from);
    std::ranges::sort(all);
    return joined(all);
}
static std::string path(const Network &n, const std::string &from, const std::string &to) { return joined(n.path(from, to)); }

/* The example of the exercise: a triangle, a host behind it, and one alone. */
static const std::string EXAMPLE = "A-B B-C C-A C-D E";

TEST(everyone_on_the_same_side_is_reachable)
{
    CHECK_EQ(reachable(network("A-B"), "A"), "A B");
    CHECK_EQ(reachable(network("A-B B-C C-D"), "A"), "A B C D");
}
TEST(a_link_goes_both_ways)
{
    Network n = network("A-B B-C C-D");
    CHECK_EQ(reachable(n, "D"), "A B C D");
    CHECK_EQ(path(n, "D", "A"), "D C B A");
}
TEST(in_a_cycle_each_host_is_visited_once)
{
    Network n = network(EXAMPLE);
    for (const char *from : {"A", "B", "C", "D"})
        CHECK_EQ(reachable(n, from), "A B C D");
}
TEST(a_host_alone_reaches_only_itself)
{
    CHECK_EQ(reachable(network(EXAMPLE), "E"), "E");
    CHECK_EQ(reachable(network("X"), "X"), "X");
}
TEST(the_path_of_the_example)
{
    CHECK_EQ(path(network(EXAMPLE), "A", "D"), "A C D");
    CHECK_EQ(path(network(EXAMPLE), "D", "B"), "D C B");
}
TEST(without_a_way_the_path_is_empty)
{
    Network n = network(EXAMPLE + " F-G");
    CHECK_EQ(path(n, "A", "E"), "");
    CHECK_EQ(path(n, "E", "A"), "");
    CHECK_EQ(path(n, "D", "G"), "");
}
TEST(the_way_to_oneself_is_one_host)
{
    CHECK_EQ(path(network(EXAMPLE), "A", "A"), "A");
    CHECK_EQ(path(network(EXAMPLE), "E", "E"), "E");
}
TEST(names_that_are_not_there)
{
    Network n = network(EXAMPLE);
    CHECK_EQ(reachable(n, "Z"), "");
    CHECK_EQ(path(n, "A", "Z"), "");
    CHECK_EQ(path(n, "Z", "A"), "");
    CHECK_EQ(path(n, "Z", "Z"), "");
}
TEST(a_long_way_found_first_does_not_win)
{
    Network n = network("A-B B-C C-D D-E E-F F-A A-G G-H H-D");
    CHECK_EQ(n.path("A", "D").size(), 4u);
    CHECK_EQ(path(n, "A", "E"), "A F E");
    CHECK_EQ(path(n, "E", "A"), "E F A");
    CHECK_EQ(path(n, "B", "F"), "B A F");
}
TEST(hosts_and_links_that_come_again_change_nothing)
{
    Network n = network("A-B B-A A-B A B C-C B-C C");
    CHECK_EQ(reachable(n, "A"), "A B C");
    CHECK_EQ(path(n, "A", "C"), "A B C");
}
TEST(every_search_begins_anew)
{
    Network n = network(EXAMPLE);
    for (int i = 0; i < 3; i++) {
        CHECK_EQ(reachable(n, "A"), "A B C D");
        CHECK_EQ(path(n, "A", "D"), "A C D");
    }
    n.add_link("D", "E");
    CHECK_EQ(reachable(n, "A"), "A B C D E");
    CHECK_EQ(path(n, "A", "E"), "A C D E");
}
/* Each path is measured against a table that is made by trying every host in between. */
TEST(in_many_networks_no_path_is_shorter)
{
    std::mt19937 dice(5);
    for (int round = 0; round < 60; round++) {
        constexpr int size = 12, far = 1000;
        Network n;
        int hops[size][size];
        std::set<std::pair<std::string, std::string>> links;
        auto name = [](int i) { return "h" + std::to_string(i); };
        for (int a = 0; a < size; a++) {
            n.add_host(name(a));
            for (int b = 0; b < size; b++)
                hops[a][b] = a == b ? 0 : far;
        }
        for (int i = 0, count = 6 + static_cast<int>(dice() % 14); i < count; i++) {
            int a = static_cast<int>(dice() % size), b = static_cast<int>(dice() % size);
            if (a == b)
                continue;
            n.add_link(name(a), name(b));
            hops[a][b] = hops[b][a] = 1;
            links.insert({name(a), name(b)});
            links.insert({name(b), name(a)});
        }
        for (int k = 0; k < size; k++)
            for (int a = 0; a < size; a++)
                for (int b = 0; b < size; b++)
                    hops[a][b] = std::min(hops[a][b], hops[a][k] + hops[k][b]);
        for (int a = 0; a < size; a++) {
            Hosts found = n.reachable(name(a));
            CHECK_EQ(found.size(), static_cast<std::size_t>(std::ranges::count_if(hops[a], [](int h) { return h < far; })));
            for (int b = 0; b < size; b++) {
                CHECK_EQ(std::ranges::count(found, name(b)), hops[a][b] < far);
                Hosts p = n.path(name(a), name(b));
                CHECK_EQ(p.size(), hops[a][b] < far ? static_cast<std::size_t>(hops[a][b]) + 1 : 0);
                if (p.empty())
                    continue;
                CHECK_EQ(p.front(), name(a));
                CHECK_EQ(p.back(), name(b));
                for (std::size_t i = 1; i < p.size(); i++)
                    CHECK(links.contains({p[i - 1], p[i]}));
            }
        }
    }
}

/* 200 switches around a center, with 100 hosts each. */
static Network big()
{
    Network n;
    for (int s = 0; s < 200; s++) {
        std::string at = "switch" + std::to_string(s);
        n.add_link("center", at);
        for (int h = 0; h < 100; h++)
            n.add_link(at, at + "-host" + std::to_string(h));
    }
    return n;
}
TEST_WITHIN(twenty_thousand_hosts_are_searched_quickly, 3)
{
    Network n = big();
    CHECK_EQ(n.reachable("switch7-host7").size(), 20201u);
    CHECK_EQ(path(n, "switch7-host7", "switch199-host99"), "switch7-host7 switch7 center switch199 switch199-host99");
}

} // namespace tests
