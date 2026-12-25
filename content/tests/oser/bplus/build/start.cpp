#include <array>
#include <cstddef>
#include <cstdint>
#include <iostream>
#include <optional>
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

/* An index as it lies on the disk: its pages, and the ID of the root, which no page tells. */
struct image {
    std::vector<page> pages;
    std::uint16_t root;
};

/* Builds the index. Nothing if the keys do not increase. */
std::optional<image> build(const std::vector<record> &records)
{
    (void)records;
    return {};
}

int main()
{
    int count;
    std::cin >> count;
    std::vector<record> records;
    for (int key = 1; key <= count; key++)
        records.push_back({ std::uint16_t(key), std::uint16_t(2 * key) });
    auto made = build(records);
    std::cout << (made ? made->pages.size() : 0) << " 0\n";
}
