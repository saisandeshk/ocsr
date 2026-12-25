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
        if (at == table.size()) {
            at = 0;
            return step::end;
        }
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

/* Only the column customer of each order. */
class projection : public source<std::uint16_t> {
    source<order> &from;

public:
    explicit projection(source<order> &from) : from(from)
    {
    }
    step next(std::uint16_t &row) override
    {
        order whole;
        step what = from.next(whole);
        if (what == step::row)
            row = whole.customer;
        return what;
    }
    void reset() override
    {
        from.reset();
    }
};

int main()
{
    const std::vector<order> orders{ { 1, 7 }, { 2, 7 }, { 3, 8 }, { 4, 9 }, { 5, 10 }, { 6, 7 } };
    scan all(orders);
    filter some(all, 2);
    projection customers(some);
    for (std::uint16_t row; customers.next(row) == step::row;)
        std::cout << row << '\n';
}
