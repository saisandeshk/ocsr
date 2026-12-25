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
public:
    explicit scan(const std::vector<Row> &table)
    {
        (void)table;
    }
    step next(Row &row) override
    {
        (void)row;
        return step::error;
    }
    void reset() override
    {
    }
};

/* The orders whose ID is at least minimum. */
class filter : public source<order> {
public:
    filter(source<order> &from, std::uint16_t minimum)
    {
        (void)from, (void)minimum;
    }
    step next(order &row) override
    {
        (void)row;
        return step::error;
    }
    void reset() override
    {
    }
};

/* Only the column customer of each order. */
class projection : public source<std::uint16_t> {
public:
    explicit projection(source<order> &from)
    {
        (void)from;
    }
    step next(std::uint16_t &row) override
    {
        (void)row;
        return step::error;
    }
    void reset() override
    {
    }
};

int main()
{
    std::vector<order> orders{ { 1, 7 }, { 2, 7 }, { 3, 8 }, { 4, 9 }, { 5, 10 }, { 6, 7 } };
    scan all(orders);
    filter some(all, 2);
    projection customers(some);
    for (std::uint16_t row; customers.next(row) == step::row;)
        std::cout << row << '\n';
}
