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

/* A key that divides two subtrees: the smallest one in `child`. */
struct separator {
    std::uint16_t key, child;
};

struct internal {
    std::uint16_t first; /* the child with the keys below all separators */
    std::vector<separator> rest;
};

/* An internal page with one to four separators, by increasing key. */
page encode_internal(std::uint16_t first, const std::vector<separator> &rest)
{
    (void)first, (void)rest;
    return {};
}

/* What an internal page holds, or nothing if these bytes are none of an index with so many pages. */
std::optional<internal> decode_internal(std::span<const std::uint8_t> bytes, std::size_t page_count)
{
    (void)bytes, (void)page_count;
    return {};
}

/* The pages, which nobody reads but through read_page. */
struct disk {
    std::vector<page> pages;
    std::size_t reads = 0;

    /* The page with this ID, or nullptr. */
    const page *read_page(std::uint16_t id)
    {
        (void)id;
        return nullptr;
    }
};

enum class outcome { found, missing, broken };

/* Looks a key up, and writes its value when it is found. */
outcome find(disk &d, std::uint16_t root, std::uint16_t key, std::uint16_t &value)
{
    (void)d, (void)root, (void)key, (void)value;
    return outcome::broken;
}

int main()
{
    for (int byte : encode_internal(0, { { 6, 1 }, { 11, 2 } }))
        std::cout << byte << ' ';
    std::cout << '\n';
}
