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

/* An index that was found to be valid when it was opened. */
class bplus_index {
public:
    /* Nothing if these pages, with this root, are not a valid index. */
    static std::optional<bplus_index> open(std::vector<page> pages, std::uint16_t root)
    {
        (void)pages, (void)root;
        return bplus_index{};
    }

    std::optional<std::uint16_t> find(std::uint16_t key)
    {
        (void)key;
        return {};
    }

    /* The records with lo <= key < hi; none if lo > hi. */
    std::vector<record> range(std::uint32_t lo, std::uint32_t hi)
    {
        (void)lo, (void)hi;
        return {};
    }

    /* How many pages find and range have asked for since it was opened. */
    std::size_t requests() const
    {
        return 0;
    }
};

int main()
{
    std::vector<page> pages; /* fill them with your builder */
    auto index = bplus_index::open(pages, 0);
    std::cout << (index ? "valid\n" : "refused\n");
}
