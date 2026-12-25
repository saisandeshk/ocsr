#include <array>
#include <cstddef>
#include <cstdint>
#include <iostream>
#include <optional>
#include <span>
#include <vector>

using page = std::array<std::uint8_t, 20>;

constexpr std::uint16_t no_page = 65535; /* the link of the last leaf */

struct record {
    std::uint16_t key, value;
};

struct leaf {
    std::vector<record> records;
    std::uint16_t next; /* the leaf to the right, or no_page */
};

/* A leaf with these records: at most four, by increasing key. */
page encode_leaf(const std::vector<record> &records, std::uint16_t next)
{
    (void)records, (void)next;
    return {};
}

/* What a leaf holds, or nothing if these bytes are no leaf of an index with so many pages. */
std::optional<leaf> decode_leaf(std::span<const std::uint8_t> bytes, std::size_t page_count)
{
    (void)bytes, (void)page_count;
    return {};
}

int main()
{
    for (int byte : encode_leaf({ { 1, 20 }, { 257, 7 } }, no_page))
        std::cout << byte << ' ';
    std::cout << '\n';
}
