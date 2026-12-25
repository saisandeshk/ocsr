#include <cstddef>
#include <cstdint>
#include <iostream>
#include <utility>
#include <vector>

struct order {
    std::uint16_t id, customer;
};

struct customer {
    std::uint16_t id, segment;
};

enum class step { row, end, error };

/* Where rows come from, one at each request. */
template <class Row>
struct source {
    virtual ~source() = default;
    virtual step next(Row &row) = 0; /* there is a new row only when it returns step::row */
    virtual void reset() = 0;        /* the next request gets the first row again */
};

/* An order and the segment of its customer. */
struct match {
    std::uint16_t order, segment;
};

/* A row for each order and customer with the same key. */
class hash_join : public source<match> {
    source<order> &orders;
    source<customer> &customers;
    std::size_t (*hash)(std::uint16_t);
    std::vector<std::vector<customer>> buckets; /* empty until the first request */
    order probe{};
    const std::vector<customer> *bucket = nullptr; /* where the customers of probe are, if it has any left */
    std::size_t at = 0;                            /* in that bucket */
    std::size_t build_rows = 0, probe_rows = 0, compared = 0, rows = 0;

    std::vector<customer> &bucket_of(std::uint16_t key)
    {
        return buckets[hash(key) % buckets.size()];
    }

    /* Reads all customers, then makes as many buckets as there are rows. */
    step build()
    {
        std::vector<customer> all;
        step what;
        for (customer one; (what = customers.next(one)) == step::row;)
            all.push_back(one);
        if (what == step::error)
            return what;
        buckets.resize(all.size() + 1);
        for (const customer &one : all) {
            std::erase_if(bucket_of(one.id), [&](const customer &old) { return old.id == one.id; });
            bucket_of(one.id).push_back(one);
        }
        build_rows += all.size();
        return step::row;
    }

public:
    hash_join(source<order> &orders, source<customer> &customers, std::size_t (*hash)(std::uint16_t))
        : orders(orders), customers(customers), hash(hash)
    {
    }
    step next(match &row) override
    {
        if (buckets.empty() && build() == step::error)
            return step::error;
        for (;;) {
            for (; bucket && at < bucket->size(); at++) {
                compared++;
                if (const customer &one = (*bucket)[at]; one.id == probe.customer) {
                    row = { probe.id, one.segment };
                    at++;
                    rows++;
                    return step::row;
                }
            }
            bucket = nullptr;
            if (step what = orders.next(probe); what != step::row)
                return what;
            probe_rows++;
            bucket = &bucket_of(probe.customer);
            at = 0;
        }
    }
    /* The table stays: the customers have not changed. */
    void reset() override
    {
        orders.reset();
        bucket = nullptr;
    }

    std::size_t built() const
    {
        return build_rows;
    }
    std::size_t probes() const
    {
        return probe_rows;
    }
    std::size_t comparisons() const
    {
        return compared;
    }
    std::size_t emitted() const
    {
        return rows;
    }
};

/* A table as a source, without a filter. */
template <class Row>
struct rows : source<Row> {
    std::vector<Row> all;
    std::size_t at = 0;

    explicit rows(std::vector<Row> all) : all(std::move(all))
    {
    }
    step next(Row &row) override
    {
        if (at == all.size())
            return step::end;
        row = all[at++];
        return step::row;
    }
    void reset() override
    {
        at = 0;
    }
};

int main()
{
    using hash = std::size_t (*)(std::uint16_t);
    for (hash h : { hash([](std::uint16_t key) -> std::size_t { return key; }),
                    hash([](std::uint16_t) -> std::size_t { return 0; }) }) {
        rows<order> orders({ { 2, 7 }, { 3, 8 }, { 4, 9 }, { 5, 10 }, { 6, 7 } });
        rows<customer> customers({ { 7, 2 }, { 8, 1 }, { 9, 2 } });
        hash_join join(orders, customers, h);
        for (match row; join.next(row) == step::row;)
            std::cout << row.order << ' ' << row.segment << '\n';
        std::cout << join.built() << " built, " << join.probes() << " probes, " << join.comparisons()
                  << " comparisons, " << join.emitted() << " rows\n";
    }
}
