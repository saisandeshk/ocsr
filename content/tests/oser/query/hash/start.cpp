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
class hash_join : public source<match> {
public:
    /* hash says where a key goes. It may send all of them to the same place. */
    hash_join(source<order> &orders, source<customer> &customers, std::size_t (*hash)(std::uint16_t))
    {
        (void)orders, (void)customers, (void)hash;
    }
    step next(match &row) override
    {
        (void)row;
        return step::error;
    }
    void reset() override
    {
    }

    std::size_t built() const /* customers put into the table */
    {
        return 0;
    }
    std::size_t probes() const /* orders looked up in it */
    {
        return 0;
    }
    std::size_t comparisons() const /* of an order's key with a stored key */
    {
        return 0;
    }
    std::size_t emitted() const /* rows returned */
    {
        return 0;
    }
};

int main()
{
    std::vector<order> orders{ { 1, 7 }, { 2, 7 }, { 3, 8 }, { 4, 9 }, { 5, 10 }, { 6, 7 } };
    std::vector<customer> customers{ { 7, 2 }, { 8, 1 }, { 9, 2 } };
    std::cout << orders.size() << " orders, " << customers.size() << " customers\n";
}
