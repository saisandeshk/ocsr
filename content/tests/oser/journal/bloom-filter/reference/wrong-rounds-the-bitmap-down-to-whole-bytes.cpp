#include <cstddef>
#include <cstdint>
#include <iostream>
#include <map>
#include <optional>
#include <ranges>
#include <string>
#include <string_view>
#include <utility>
#include <vector>

/* A Bloom filter over keys that stay as they are. */
class maybe {
    std::vector<unsigned char> bitmap;
    std::size_t bits;
    int positions;

    /* FNV-1a, and then a mix after which every bit of the result depends on every bit of the key. */
    static std::uint64_t hash(std::string_view key)
    {
        std::uint64_t h = 0xcbf29ce484222325;
        for (unsigned char byte : key)
            h = (h ^ byte) * 0x100000001b3;
        h = (h ^ h >> 33) * 0xff51afd7ed558ccd;
        h = (h ^ h >> 33) * 0xc4ceb9fe1a85ec53;
        return h ^ h >> 33;
    }

    /* The positions of a key: its two half hashes are a start and a step. */
    auto places(std::string_view key) const
    {
        const std::uint64_t h = hash(key);
        return std::views::iota(0, positions) | std::views::transform([h, size = bits](int i) {
                   return ((h & 0xffffffff) + std::uint64_t(i) * (h >> 32 | 1)) % size;
               });
    }

public:
    /* bits and positions (of each key) are at least 1. */
    maybe(const std::vector<std::string> &keys, std::size_t size, int n) : bitmap(size / 8), bits(size), positions(n)
    {
        for (const std::string &key : keys)
            for (std::size_t at : places(key))
                bitmap[at / 8] |= static_cast<unsigned char>(1 << at % 8);
    }

    /* false: certainly not one of the keys. true: possibly one. */
    bool has(std::string_view key) const
    {
        for (std::size_t at : places(key))
            if (!(bitmap[at / 8] >> at % 8 & 1))
                return false;
        return true;
    }
};

struct counts {
    std::size_t found = 0;           /* lookups of keys that are there */
    std::size_t avoided = 0;         /* absent, as the filter said */
    std::size_t false_positives = 0; /* absent, as only the index said */

    /* The share of false positives among the lookups of absent keys. */
    double false_positive_rate() const
    {
        const std::size_t absent = avoided + false_positives;
        return absent ? double(false_positives) / double(absent) : 0;
    }
};

/* A compacted segment: an exact index, and a filter in front of it. */
class segment {
    std::map<std::string, std::string, std::less<>> index;
    maybe filter;
    counts count;

public:
    segment(std::map<std::string, std::string> pairs, std::size_t bits, int positions)
        : index(pairs.begin(), pairs.end()),
          filter(std::views::keys(pairs) | std::ranges::to<std::vector>(), bits, positions)
    {
    }

    std::optional<std::string> find(std::string_view key)
    {
        if (!filter.has(key)) {
            count.avoided++;
            return {};
        }
        auto at = index.find(key);
        if (at == index.end()) {
            count.false_positives++;
            return {};
        }
        count.found++;
        return at->second;
    }

    counts so_far() const /* of all calls of find */
    {
        return count;
    }
};

int main()
{
    segment colors({ { "red", "1" }, { "blue", "2" } }, 1, 1);
    for (const char *key : { "red", "blue", "green" })
        std::cout << key << ": " << colors.find(key).value_or("absent") << '\n';

    std::map<std::string, std::string> pairs;
    for (int i = 0; i < 10000; i++)
        pairs["key" + std::to_string(i)] = "value";
    for (std::size_t bits_of_a_key : { 4, 16 }) {
        segment many(pairs, bits_of_a_key * pairs.size(), 4);
        for (int i = 0; i < 10000; i++)
            many.find("absent" + std::to_string(i));
        std::cout << bits_of_a_key << " bits for each key: " << many.so_far().avoided << " of 10000 lookups avoided, "
                  << 100 * many.so_far().false_positive_rate() << "% false positives\n";
    }
}
