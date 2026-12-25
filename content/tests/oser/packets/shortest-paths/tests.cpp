#define main your_main
#include YOURS
#undef main
#include "check.h"
#include <algorithm>
#include <map>
#include <random>

namespace tests {

constexpr std::int64_t LONGEST = INT64_MAX;

/* A network from its links with their delays, "A-B:2 B-C:3", and hosts without any, "E". */
static Network network(const std::string &described)
{
    Network n;
    std::istringstream words(described);
    for (std::string word; words >> word;) {
        std::size_t dash = word.find('-'), colon = word.find(':');
        if (dash == std::string::npos)
            n.add_host(word);
        else
            n.add_link(word.substr(0, dash), word.substr(dash + 1, colon - dash - 1), std::stoll(word.substr(colon + 1)));
    }
    return n;
}
/* A route in words: "5: A B C, first B", or "none". */
static std::string route(const Network &n, const std::string &from, const std::string &to)
{
    std::optional<Route> r = n.cheapest(from, to);
    if (!r)
        return "none";
    std::string s = std::to_string(r->delay) + ":";
    for (const std::string &host : r->path)
        s += " " + host;
    return s + (r->first_hop.empty() ? "" : ", first " + r->first_hop);
}
static bool refused(Network &n, std::int64_t delay)
{
    try {
        n.add_link("A", "B", delay);
    } catch (const std::invalid_argument &) {
        return true;
    }
    return false;
}

TEST(one_link)
{
    CHECK_EQ(route(network("A-B:7"), "A", "B"), "7: A B, first B");
    CHECK_EQ(route(network("A-B:7"), "B", "A"), "7: B A, first A");
}
TEST(two_cheap_links_win_over_a_direct_one)
{
    CHECK_EQ(route(network("A-C:9 A-B:2 B-C:3"), "A", "C"), "5: A B C, first B");
    CHECK_EQ(route(network("A-B:2 B-C:3 A-C:9"), "C", "A"), "5: C B A, first B");
}
TEST(a_direct_link_wins_when_it_is_cheaper)
{
    CHECK_EQ(route(network("A-C:4 A-B:2 B-C:3"), "A", "C"), "4: A C, first C");
}
TEST(without_a_way_there_is_no_route)
{
    Network n = network("A-B:2 C-D:1 E");
    CHECK_EQ(route(n, "A", "E"), "none");
    CHECK_EQ(route(n, "E", "A"), "none");
    CHECK_EQ(route(n, "A", "D"), "none");
}
TEST(the_way_to_oneself_costs_nothing)
{
    CHECK_EQ(route(network("A-B:2 E"), "A", "A"), "0: A");
    CHECK_EQ(route(network("A-B:2 E"), "E", "E"), "0: E");
}
TEST(names_that_are_not_there)
{
    Network n = network("A-B:2");
    CHECK_EQ(route(n, "A", "Z"), "none");
    CHECK_EQ(route(n, "Z", "A"), "none");
    CHECK_EQ(route(n, "Z", "Z"), "none");
}
TEST(a_host_that_was_found_early_can_still_get_a_better_way)
{
    /* D is first seen for 20, then for 11, and only then for 4. */
    CHECK_EQ(route(network("A-D:20 A-B:1 B-D:10 B-C:1 C-D:2"), "A", "D"), "4: A B C D, first B");
    /* And what lies behind D gets better with it. */
    CHECK_EQ(route(network("A-D:20 D-E:1 A-B:1 B-D:10 B-C:1 C-D:2"), "A", "E"), "5: A B C D E, first B");
}
TEST(the_cheapest_next_link_can_be_the_wrong_one)
{
    CHECK_EQ(route(network("A-B:1 B-D:100 A-C:5 C-D:5"), "A", "D"), "10: A C D, first C");
}
TEST(links_without_delay)
{
    CHECK_EQ(route(network("A-B:0 B-C:0 A-C:1"), "A", "C"), "0: A B C, first B");
    CHECK_EQ(route(network("A-B:0 B-A:0 B-C:3"), "A", "C"), "3: A B C, first B");
}
TEST(of_several_links_the_cheapest_counts)
{
    CHECK_EQ(route(network("A-B:5 A-B:2 A-B:8"), "A", "B"), "2: A B, first B");
    CHECK_EQ(route(network("A-B:2 B-A:5 B-C:1"), "C", "A"), "3: C B A, first B");
}
TEST(a_negative_delay_is_refused)
{
    Network n = network("A-C:1 C-B:1");
    CHECK(refused(n, -1));
    CHECK(refused(n, INT64_MIN));
    CHECK_EQ(route(n, "A", "B"), "2: A C B, first C"); /* the link that was refused is not there */
    CHECK(!refused(n, 0));
}
TEST(delays_need_more_than_32_bits)
{
    CHECK_EQ(route(network("A-B:3000000000 B-C:3000000000"), "A", "C"), "6000000000: A B C, first B");
    CHECK_EQ(route(network("A-B:3000000000 B-C:3000000000 A-C:2000000000"), "A", "C"), "2000000000: A C, first C");
}
TEST(a_sum_that_is_too_large_is_no_bargain)
{
    Network n;
    n.add_link("A", "B", LONGEST - 1);
    n.add_link("B", "C", LONGEST - 1);
    CHECK_EQ(route(n, "A", "C"), "none");
    CHECK_EQ(route(n, "A", "B"), std::to_string(LONGEST - 1) + ": A B, first B");
    n.add_link("A", "C", 1000);
    CHECK_EQ(route(n, "A", "C"), "1000: A C, first C");
    CHECK_EQ(route(n, "B", "C"), std::to_string(LONGEST - 1) + ": B C, first C");
}
/* Every delay is worked out a second time, by trying every link again and again until nothing gets better. */
TEST(in_many_networks_no_route_is_cheaper)
{
    std::mt19937 dice(6);
    for (int round = 0; round < 60; round++) {
        constexpr int size = 10;
        auto name = [](int i) { return std::string(1, static_cast<char>('a' + i)); };
        Network n;
        std::map<std::pair<std::string, std::string>, std::int64_t> links;
        for (int i = 0; i < size; i++)
            n.add_host(name(i));
        for (int i = 0, count = 5 + static_cast<int>(dice() % 25); i < count; i++) {
            std::string a = name(static_cast<int>(dice() % size)), b = name(static_cast<int>(dice() % size));
            std::int64_t delay = dice() % 30;
            n.add_link(a, b, delay);
            for (auto pair : {std::pair{a, b}, std::pair{b, a}})
                links[pair] = links.contains(pair) ? std::min(links[pair], delay) : delay;
        }
        for (int from = 0; from < size; from++) {
            std::map<std::string, std::int64_t> least{{name(from), 0}};
            for (int again = 0; again < size; again++)
                for (const auto &[ends, delay] : links)
                    if (least.contains(ends.first)) {
                        std::int64_t all = least[ends.first] + delay;
                        if (!least.contains(ends.second) || least[ends.second] > all)
                            least[ends.second] = all;
                    }
            for (int to = 0; to < size; to++) {
                std::optional<Route> r = n.cheapest(name(from), name(to));
                CHECK_EQ(r.has_value(), least.contains(name(to)));
                if (!r)
                    continue;
                CHECK_EQ(r->delay, least[name(to)]);
                CHECK_EQ(r->path.front(), name(from));
                CHECK_EQ(r->path.back(), name(to));
                CHECK_EQ(r->first_hop, r->path.size() > 1 ? r->path[1] : "");
                std::int64_t sum = 0;
                for (std::size_t i = 1; i < r->path.size(); i++) {
                    CHECK(links.contains({r->path[i - 1], r->path[i]}));
                    sum += links[{r->path[i - 1], r->path[i]}];
                }
                CHECK_EQ(sum, r->delay); /* the path has the delay that is told */
            }
        }
    }
}

} // namespace tests
