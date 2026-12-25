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

struct group {
    std::uint16_t segment;
    std::uint64_t count;
};

/* Keeps a counter for each segment. */
class group_count : public source<group> {
public:
    explicit group_count(source<match> &from)
    {
        (void)from;
    }
    step next(group &row) override
    {
        (void)row;
        return step::error;
    }
    void reset() override
    {
    }
};

/* Sorts the segments first, then counts neighbors that are equal. */
class sorted_count : public source<group> {
public:
    explicit sorted_count(source<match> &from)
    {
        (void)from;
    }
    step next(group &row) override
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
    std::vector<match> matches{ { 2, 2 }, { 3, 1 }, { 4, 2 }, { 6, 2 } };
    std::cout << matches.size() << " matches\n";
}
