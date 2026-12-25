#include <cstddef>
#include <cstdint>
#include <iostream>
#include <optional>
#include <vector>

struct order {
    std::uint16_t id, customer;
};

struct customer {
    std::uint16_t id, segment;
};

/* An order and the segment of its customer. */
struct match {
    std::uint16_t order, segment;
};

struct group {
    std::uint16_t segment;
    std::uint64_t count;
};

/* What a plan returned, and what it did for that. */
struct result {
    std::vector<match> matches;
    std::vector<group> groups;
    std::size_t comparisons = 0;       /* of keys, by the nested loops */
    std::size_t built = 0, probes = 0; /* by the hash join */
    std::size_t pages = 0;             /* asked for by the lookups in the index */
};

result nested_plan(const std::vector<order> &orders, const std::vector<customer> &customers,
                   std::uint16_t minimum)
{
    (void)orders, (void)customers, (void)minimum;
    return {};
}

result hash_plan(const std::vector<order> &orders, const std::vector<customer> &customers,
                 std::uint16_t minimum)
{
    (void)orders, (void)customers, (void)minimum;
    return {};
}

/* Nothing when two customers have the same ID. */
std::optional<result> index_plan(const std::vector<order> &orders,
                                 const std::vector<customer> &customers, std::uint16_t minimum)
{
    (void)orders, (void)customers, (void)minimum;
    return {};
}

int main()
{
    const std::vector<order> orders{ { 1, 7 }, { 2, 7 }, { 3, 8 }, { 4, 9 }, { 5, 10 }, { 6, 7 } };
    const std::vector<customer> customers{ { 7, 2 }, { 8, 1 }, { 9, 2 } };
    std::uint16_t minimum;
    std::cin >> minimum;
    result one = nested_plan(orders, customers, minimum);
    std::cout << one.groups.size() << " groups\n";
}
