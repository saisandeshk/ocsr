#include <algorithm>
#include <cstddef>
#include <cstdint>
#include <iostream>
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

/* An order and the segment of its customer. */
struct match {
    std::uint16_t order, segment;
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
    std::vector<std::uint16_t> arrived;

    void add(std::uint16_t segment) override
    {
        if (counters[segment]++ == 0)
            arrived.push_back(segment);
    }
    std::vector<group> finish() override
    {
        std::vector<group> all;
        for (std::uint16_t segment : std::exchange(arrived, {}))
            all.push_back({ segment, counters[segment] });
        counters.clear();
        return all;
    }

public:
    using counting::counting;
};

/* Sorts the segments first, then counts neighbors that are equal. */
class sorted_count : public counting {
    std::vector<std::uint16_t> segments;

    void add(std::uint16_t segment) override
    {
        segments.push_back(segment);
    }
    std::vector<group> finish() override
    {
        std::vector<group> all;
        std::ranges::sort(segments);
        for (std::uint16_t segment : segments) {
            if (all.empty() || all.back().segment != segment)
                all.push_back({ segment, 0 });
            all.back().count++;
        }
        segments.clear();
        return all;
    }

public:
    using counting::counting;
};

/* A table as a source. */
struct rows : source<match> {
    std::vector<match> all;
    std::size_t at = 0;

    explicit rows(std::vector<match> all) : all(std::move(all))
    {
    }
    step next(match &row) override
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
    rows matches({ { 2, 2 }, { 3, 1 }, { 4, 2 }, { 6, 2 } });
    group_count by_counter(matches);
    sorted_count by_sorting(matches);
    for (source<group> *way : std::initializer_list<source<group> *>{ &by_counter, &by_sorting }) {
        way->reset();
        for (group row; way->next(row) == step::row;)
            std::cout << row.segment << ' ' << row.count << '\n';
    }
}
