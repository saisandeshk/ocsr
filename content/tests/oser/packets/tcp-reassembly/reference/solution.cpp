#include <algorithm>
#include <cstdint>
#include <iostream>
#include <iterator>
#include <map>
#include <string>
#include <vector>

/* One line of the input. */
struct Segment {
    char direction; /* > or < */
    std::uint32_t sequence;
    std::string flags; /* S and F take a position */
    std::uint32_t length;
};

/* Positions from `begin` up to, but not including, `end`. They are counted in 64 bits, where nothing wraps. */
struct Range {
    std::int64_t begin, end;
    bool is_new;
};

class Direction {
public:
    std::vector<Range> add(const Segment &s)
    {
        const bool syn = s.flags.contains('S'), fin = s.flags.contains('F');
        const std::int64_t begin = position(s.sequence), end = begin + syn + s.length + fin;
        std::vector<Range> parts = compare(begin, end);
        for (const Range &part : parts)
            if (part.is_new) {
                bytes += part.end - part.begin;
                // The flags take a position, but they are no bytes.
                bytes -= syn && part.begin == begin;
                bytes -= fin && part.end == end;
            }
        insert(begin, end);
        return parts;
    }

    std::int64_t count() const { return bytes; }

    std::vector<Range> missing() const
    {
        std::vector<Range> gaps;
        for (auto r = seen.begin(); r != seen.end() && std::next(r) != seen.end(); ++r)
            gaps.push_back({r->second, std::next(r)->first, false});
        return gaps;
    }

private:
    std::map<std::int64_t, std::int64_t> seen; /* begin and end: apart from each other, with a gap between any two */
    std::int64_t bytes = 0;

    // The 32 bits of a sequence number fit many positions. The nearest to the highest so far is meant.
    std::int64_t position(std::uint32_t sequence) const
    {
        if (seen.empty())
            return sequence;
        const std::int64_t highest = seen.rbegin()->second - 1;
        return highest + static_cast<std::int32_t>(sequence - static_cast<std::uint32_t>(highest));
    }

    std::vector<Range> compare(std::int64_t begin, std::int64_t end) const
    {
        std::vector<Range> parts;
        auto known = seen.upper_bound(begin);
        if (known != seen.begin() && std::prev(known)->second > begin)
            --known;
        while (begin < end) {
            if (known == seen.end() || known->first >= end) {
                parts.push_back({begin, end, true});
                break;
            }
            if (begin < known->first)
                parts.push_back({begin, known->first, true});
            const std::int64_t from = std::max(begin, known->first), to = std::min(end, known->second);
            parts.push_back({from, to, false});
            begin = to;
            ++known;
        }
        return parts;
    }

    void insert(std::int64_t begin, std::int64_t end)
    {
        if (begin == end)
            return;
        auto r = seen.upper_bound(begin);
        if (r != seen.begin() && std::prev(r)->second >= begin)
            --r;
        while (r != seen.end() && r->first <= end) {
            begin = std::min(begin, r->first);
            end = std::max(end, r->second);
            r = seen.erase(r);
        }
        seen.emplace(begin, end);
    }
};

static std::ostream &operator<<(std::ostream &out, const Range &r)
{
    return out << static_cast<std::uint32_t>(r.begin) << "-" << static_cast<std::uint32_t>(r.end - 1);
}

int main()
{
    std::map<char, Direction, std::greater<>> directions; // > before <
    Segment s;
    while (std::cin >> s.direction >> s.sequence >> s.flags >> s.length) {
        std::cout << s.direction;
        std::vector<Range> parts = directions[s.direction].add(s);
        for (const Range &part : parts)
            std::cout << (part.is_new ? " new " : " again ") << part;
        std::cout << (parts.empty() ? " nothing\n" : "\n");
    }
    for (const auto &[sign, direction] : directions) {
        std::cout << sign << " " << direction.count() << " bytes";
        std::string before = ", missing ";
        for (const Range &gap : direction.missing()) {
            std::cout << before << gap;
            before = " ";
        }
        std::cout << "\n";
    }
}
