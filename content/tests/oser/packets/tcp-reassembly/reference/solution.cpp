#include <algorithm>
#include <cstdint>
#include <iostream>
#include <iterator>
#include <map>
#include <sstream>
#include <string>
#include <vector>

/* The positions of one direction that were seen. Inside they are counted on where the sequence numbers begin again at 0. */
class seen {
    using position = std::int64_t;
    std::map<position, position> ranges; /* begin and end, which is behind the last one. They never touch. */

public:
    struct piece {
        position begin, end;
        bool fresh;
    };

    /* What of this segment is new and what is not, in order. */
    std::vector<piece> add(std::uint32_t number, position length)
    {
        /* The number means the position that is nearest to the end of what was seen. */
        const position end = ranges.empty() ? number : ranges.rbegin()->second;
        const position first = end + std::int32_t(number - std::uint32_t(end)), behind = first + length;
        std::vector<piece> pieces;
        if (length == 0)
            return pieces;

        position at = first, whole_begin = first, whole_end = behind;
        auto r = ranges.upper_bound(first);
        if (r != ranges.begin() && std::prev(r)->second >= first)
            --r;
        while (r != ranges.end() && r->first <= behind) { /* each range that overlaps or touches becomes a part of this one */
            if (r->first > at)
                pieces.push_back({ at, r->first, true });
            if (const position b = std::max(at, r->first), e = std::min(behind, r->second); b < e)
                pieces.push_back({ b, e, false });
            at = std::max(at, r->second);
            whole_begin = std::min(whole_begin, r->first);
            whole_end = std::max(whole_end, r->second);
            r = ranges.erase(r);
        }
        if (at < behind)
            pieces.push_back({ at, behind, true });
        ranges.emplace(whole_begin, whole_end);
        return pieces;
    }

    /* The ranges between the first and the last position that were not seen. */
    std::vector<piece> gaps() const
    {
        std::vector<piece> all;
        for (auto r = ranges.begin(); r != ranges.end() && std::next(r) != ranges.end(); ++r)
            all.push_back({ r->second, std::next(r)->first, false });
        return all;
    }

    position count() const
    {
        position n = 0;
        for (const auto &[begin, end] : ranges)
            n += end - begin;
        return n;
    }
};

static std::string shown(const seen::piece &p)
{
    return std::to_string(std::uint32_t(p.begin)) + '-' + std::to_string(std::uint32_t(p.end - 1));
}

int main()
{
    seen there, back;
    for (std::string line; std::getline(std::cin, line);) {
        std::istringstream words(line);
        char direction;
        std::uint32_t number, length;
        words >> direction >> number >> length;
        for (std::string flag; words >> flag;)
            length += flag == "SYN" || flag == "FIN";

        std::string text;
        for (const seen::piece &p : (direction == '>' ? there : back).add(number, length))
            text += (text.empty() ? "" : ", ") + shown(p) + (p.fresh ? " new" : " again");
        std::cout << direction << ' ' << (text.empty() ? "nothing" : text) << '\n';
    }
    for (const seen *side : { &there, &back }) {
        if (side->count() == 0)
            continue;
        std::string missing;
        for (const seen::piece &gap : side->gaps())
            missing += ' ' + shown(gap);
        std::cout << (side == &there ? '>' : '<') << ' ' << side->count() << " positions, missing"
                  << (missing.empty() ? " nothing" : missing) << '\n';
    }
}
