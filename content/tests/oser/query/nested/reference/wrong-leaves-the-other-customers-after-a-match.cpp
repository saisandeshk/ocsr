#include <cstddef>
#include <cstdint>
#include <iostream>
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
                    has_outer = false;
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
    rows<order> orders({ { 2, 7 }, { 3, 8 }, { 4, 9 }, { 5, 10 }, { 6, 7 } });
    rows<customer> customers({ { 7, 2 }, { 8, 1 }, { 9, 2 } });
    nested_join join(orders, customers);
    for (match row; join.next(row) == step::row;)
        std::cout << row.order << ' ' << row.segment << '\n';
    std::cout << join.comparisons() << " comparisons\n";
}
