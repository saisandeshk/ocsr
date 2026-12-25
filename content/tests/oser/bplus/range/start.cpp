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

/* The records with lo <= key < hi, by increasing key. Nothing if lo > hi, or if the way is broken. */
std::optional<std::vector<record>> range(disk &d, std::uint16_t root,
                                         std::uint32_t lo, std::uint32_t hi)
{
    (void)d, (void)root, (void)lo, (void)hi;
    return {};
}

int main()
{
    disk d;
    auto some = range(d, 0, 3, 7);
    std::cout << (some ? some->size() : 0) << " records\n";
}
