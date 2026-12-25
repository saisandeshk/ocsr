#include "index.h"
#include "operators.h"
#include <algorithm>
#include <cstddef>
#include <cstdint>
#include <iostream>
#include <optional>
#include <string>
#include <vector>

/* What a plan returned, and what it did for that. */
struct result {
    std::vector<match> matches;
    std::vector<group> groups;
    std::size_t comparisons = 0;       /* of keys, by the nested loops */
    std::size_t built = 0, probes = 0; /* by the hash join */
    std::size_t pages = 0;             /* asked for by the lookups in the index */
    std::size_t orders = 0;            /* that passed the filter */
};

/* Passes rows on and keeps them. */
template <class Row>
class tap : public source<Row> {
    source<Row> &from;

public:
    std::vector<Row> rows;

    explicit tap(source<Row> &from) : from(from)
    {
    }
    step next(Row &row) override
    {
        step what = from.next(row);
        if (what == step::row)
            rows.push_back(row);
        return what;
    }
    void reset() override
    {
        from.reset();
        rows.clear();
    }
};

/* Looks up the customer of each order. An ID that is in the index is there once. */
class index_join : public source<match> {
    source<order> &orders;
    bplus_index &customers;

public:
    index_join(source<order> &orders, bplus_index &customers) : orders(orders), customers(customers)
    {
    }
    step next(match &row) override
    {
        order one;
        step what;
        while ((what = orders.next(one)) == step::row)
            if (auto segment = customers.find(one.customer)) {
                row = { one.id, *segment };
                break;
            }
        return what;
    }
    void reset() override
    {
        orders.reset();
    }
};

/* What all plans have in common: they group what the join gives. */
class late_filter : public source<match> {
    source<match> &from;
    std::uint16_t minimum;

public:
    late_filter(source<match> &from, std::uint16_t minimum) : from(from), minimum(minimum)
    {
    }
    step next(match &row) override
    {
        step what;
        while ((what = from.next(row)) == step::row && row.order < minimum)
            ;
        return what;
    }
    void reset() override
    {
        from.reset();
    }
};

static result finish(source<match> &all, const tap<order> &filtered, std::uint16_t minimum)
{
    result r;
    late_filter join(all, minimum);
    tap<match> joined(join);
    group_count groups(joined);
    for (group one; groups.next(one) == step::row;)
        r.groups.push_back(one);
    r.matches = std::move(joined.rows);
    r.orders = filtered.rows.size();
    return r;
}

result nested_plan(const std::vector<order> &orders, const std::vector<customer> &customers,
                   std::uint16_t minimum)
{
    scan all(orders);
    filter some(all, 0);
    tap<order> filtered(some);
    scan right(customers);
    nested_join join(filtered, right);
    result r = finish(join, filtered, minimum);
    r.comparisons = join.comparisons();
    return r;
}

result hash_plan(const std::vector<order> &orders, const std::vector<customer> &customers,
                 std::uint16_t minimum)
{
    scan all(orders);
    filter some(all, 0);
    tap<order> filtered(some);
    scan right(customers);
    hash_join join(filtered, right, [](std::uint16_t key) -> std::size_t { return key; });
    result r = finish(join, filtered, minimum);
    r.built = join.built();
    r.probes = join.probes();
    return r;
}

/* Nothing when two customers have the same ID. */
std::optional<result> index_plan(const std::vector<order> &orders, const std::vector<customer> &customers,
                                 std::uint16_t minimum)
{
    std::vector<record> records;
    for (const customer &one : customers)
        records.push_back({ one.id, one.segment });
    std::ranges::sort(records, {}, &record::key);
    auto made = build(records); /* refuses a key that comes twice */
    if (!made)
        return {};
    auto index = bplus_index::open(std::move(made->pages), made->root);
    if (!index)
        return {};

    scan all(orders);
    filter some(all, 0);
    tap<order> filtered(some);
    index_join join(filtered, *index);
    result r = finish(join, filtered, minimum);
    r.pages = index->requests();
    return r;
}

static void explain(const std::string &join, const std::string &right, std::size_t orders, const result &r)
{
    std::cout << "group by segment: " << r.matches.size() << " in, " << r.groups.size() << " out\n  " << join
              << ": " << r.orders << " orders in, " << r.matches.size() << " out\n    filter: " << orders
              << " in, " << r.orders << " out\n      scan orders\n    " << right << '\n';
}

static std::uint64_t count_of(const result &r, std::uint16_t segment)
{
    auto at = std::ranges::find(r.groups, segment, &group::segment);
    return at == r.groups.end() ? 0 : at->count;
}

int main(int argc, char **argv)
{
    const std::vector<order> orders{ { 1, 7 }, { 2, 7 }, { 3, 8 }, { 4, 9 }, { 5, 10 }, { 6, 7 } };
    const std::vector<customer> customers{ { 7, 2 }, { 8, 1 }, { 9, 2 } };
    std::uint16_t minimum;
    std::cin >> minimum;
    const result nested = nested_plan(orders, customers, minimum), hashed = hash_plan(orders, customers, minimum),
                 indexed = index_plan(orders, customers, minimum).value();
    if (argc > 1 && std::string(argv[1]) == "explain") {
        explain("nested loops, " + std::to_string(nested.comparisons) + " comparisons", "scan customers",
                orders.size(), nested);
        explain("hash join, " + std::to_string(hashed.probes) + " probes",
                "build from customers, " + std::to_string(hashed.built) + " rows", orders.size(), hashed);
        explain("lookup in the index, " + std::to_string(indexed.pages) + " pages asked for", "index of customers",
                orders.size(), indexed);
        return 0;
    }
    for (std::uint16_t segment : { 1, 2 })
        if (count_of(nested, segment) != count_of(hashed, segment) ||
            count_of(nested, segment) != count_of(indexed, segment)) {
            std::cerr << "the plans do not agree\n";
            return 1;
        }
    std::cout << count_of(nested, 1) << ' ' << count_of(nested, 2) << '\n';
}
