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

constexpr std::size_t header = 4, slot = 4, capacity = (sizeof(page) - header) / slot;

static void put(page &p, std::size_t at, std::uint16_t value)
{
    p[at] = value & 0xff;
    p[at + 1] = value >> 8;
}

static std::uint16_t get(std::span<const std::uint8_t> bytes, std::size_t at)
{
    return std::uint16_t(bytes[at] | bytes[at + 1] << 8);
}

/* A leaf with these records: at most four, by increasing key. */
page encode_leaf(const std::vector<record> &records, std::uint16_t next)
{
    page p{};
    p[0] = 1;
    p[1] = std::uint8_t(records.size());
    put(p, 2, next);
    for (std::size_t i = 0; i < records.size(); i++) {
        put(p, header + i * slot, records[i].key);
        put(p, header + i * slot + 2, records[i].value);
    }
    return p;
}

/* What a leaf holds, or nothing if these bytes are no leaf of an index with so many pages. */
std::optional<leaf> decode_leaf(std::span<const std::uint8_t> bytes, std::size_t page_count)
{
    if (bytes.size() != sizeof(page) || bytes[0] != 1 || bytes[1] > capacity)
        return {};
    leaf l{ {}, get(bytes, 2) };
    if (l.next != no_page && l.next >= page_count)
        return {};
    for (std::size_t i = 0; i < bytes[1]; i++) {
        record r{ get(bytes, header + i * slot), get(bytes, header + i * slot + 2) };
        if (r.key == no_page)
            break;
        if (i > 0 && r.key <= l.records.back().key)
            return {};
        l.records.push_back(r);
    }
    return l;
}

int main()
{
    for (int byte : encode_leaf({ { 1, 20 }, { 257, 7 } }, no_page))
        std::cout << byte << ' ';
    std::cout << '\n';
}
