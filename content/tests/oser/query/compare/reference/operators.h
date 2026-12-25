#pragma once
#include <cstddef>
#include <cstdint>
#include <map>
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

/* The rows of a table, which lives longer than the scan. */
template <class Row>
class scan : public source<Row> {
    const std::vector<Row> &table;
    std::size_t at = 0;

public:
    explicit scan(const std::vector<Row> &table) : table(table)
    {
    }
    step next(Row &row) override
    {
        if (at == table.size())
            return step::end;
        row = table[at++];
        return step::row;
    }
    void reset() override
    {
        at = 0;
    }
};

/* The orders whose ID is at least minimum. */
class filter : public source<order> {
    source<order> &from;
    std::uint16_t minimum;

public:
    filter(source<order> &from, std::uint16_t minimum) : from(from), minimum(minimum)
    {
    }
    step next(order &row) override
    {
        step what;
        while ((what = from.next(row)) == step::row && row.id < minimum)
            ;
        return what;
    }
    void reset() override
    {
        from.reset();
    }
};

/* An order and the segment of its customer. */
struct match {
    std::uint16_t order, segment;
};

/* A row for each order and customer with the same key. */
class nested_join : public source<match> {
    source<order> &orders;
    source<customer> &customers;
    order outer{};
    bool has_outer = false; /* customers stands behind the last one that outer was compared with */
    std::size_t compared = 0;

public:
    nested_join(source<order> &orders, source<customer> &customers) : orders(orders), customers(customers)
    {
    }
    step next(match &row) override
    {
        for (;;) {
            if (!has_outer) {
                if (step what = orders.next(outer); what != step::row)
                    return what;
                has_outer = true;
                customers.reset();
            }
            customer inner;
            for (step what; (what = customers.next(inner)) != step::end;) {
                if (what == step::error)
                    return what;
                compared++;
                if (inner.id == outer.customer) {
                    row = { outer.id, inner.segment };
                    return step::row;
                }
            }
            has_outer = false;
        }
    }
    void reset() override
    {
        orders.reset();
        has_outer = false;
    }
    std::size_t comparisons() const
    {
        return compared;
    }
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
        for (const customer &one : all)
            bucket_of(one.id).push_back(one);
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

struct group {
    std::uint16_t segment;
    std::uint64_t count;
};

/* What both ways to count share: any group can still change until the last match has been read. */
class counting : public source<group> {
    source<match> &from;
    std::vector<group> groups;
    std::size_t at = 0;
    bool drained = false;

    virtual void add(std::uint16_t segment) = 0;
    virtual std::vector<group> finish() = 0; /* the groups in their order, and then it is empty again */

public:
    explicit counting(source<match> &from) : from(from)
    {
    }
    step next(group &row) override
    {
        if (!drained) {
            step what;
            for (match one; (what = from.next(one)) == step::row;)
                add(one.segment);
            groups = finish();
            if (what == step::error)
                return what;
            drained = true;
            at = 0;
        }
        if (at == groups.size())
            return step::end;
        row = groups[at++];
        return step::row;
    }
    void reset() override
    {
        from.reset();
        drained = false;
    }
};

/* Keeps a counter for each segment. */
class group_count : public counting {
    std::map<std::uint16_t, std::uint64_t> counters;

    void add(std::uint16_t segment) override
    {
        counters[segment]++;
    }
    std::vector<group> finish() override
    {
        std::vector<group> all;
        for (auto [segment, count] : std::exchange(counters, {}))
            all.push_back({ segment, count });
        return all;
    }

public:
    using counting::counting;
};
