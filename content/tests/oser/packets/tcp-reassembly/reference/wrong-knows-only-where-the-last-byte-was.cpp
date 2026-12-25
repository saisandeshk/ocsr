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

        const position fresh = ranges.empty() ? first : std::clamp(end, first, behind);
        if (first < fresh)
            pieces.push_back({ first, fresh, false });
        if (fresh < behind) {
            pieces.push_back({ fresh, behind, true });
            ranges.emplace(fresh, behind);
        }
        return pieces;
    }

    /* The ranges between the first and the last position that were not seen. */
    std::vector<piece> gaps() const
    {
        std::vector<piece> all;
        for (auto r = ranges.begin(); r != ranges.end() && std::next(r) != ranges.end(); ++r)
            if (r->second < std::next(r)->first)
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
