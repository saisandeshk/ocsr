#include <cstddef>
#include <iostream>
#include <map>
#include <optional>
#include <string>
#include <string_view>
#include <vector>

/* A Bloom filter over keys that stay as they are. */
class maybe {
public:
    /* bits and positions (of each key) are at least 1. */
    maybe(const std::vector<std::string> &keys, std::size_t bits, int positions)
    {
        (void)keys, (void)bits, (void)positions;
    }

    /* false: certainly not one of the keys. true: possibly one. */
    bool has(std::string_view key) const
    {
        (void)key;
        return false;
    }
};

struct counts {
    std::size_t found = 0;           /* lookups of keys that are there */
    std::size_t avoided = 0;         /* absent, as the filter said */
    std::size_t false_positives = 0; /* absent, as only the index said */

    /* The share of false positives among the lookups of absent keys. */
    double false_positive_rate() const
    {
        return 0;
    }
};

/* A compacted segment: an exact index, and a filter in front of it. */
class segment {
public:
    segment(std::map<std::string, std::string> index, std::size_t bits, int positions)
    {
        (void)index, (void)bits, (void)positions;
    }

    std::optional<std::string> find(std::string_view key)
    {
        (void)key;
        return {};
    }

    counts so_far() const /* of all calls of find */
    {
        return {};
    }
};

int main()
{
    segment colors({ { "red", "1" }, { "blue", "2" } }, 1, 1);
    for (const char *key : { "red", "blue", "green" })
        std::cout << key << ": " << colors.find(key).value_or("absent") << '\n';
}
