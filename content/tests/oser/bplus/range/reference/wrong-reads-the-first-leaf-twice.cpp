#include <algorithm>
#include <array>
#include <cstddef>
#include <cstdint>
#include <iostream>
#include <iterator>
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
        if (i > 0 && r.key <= l.records.back().key)
            return {};
        l.records.push_back(r);
    }
    return l;
}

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
    page p{};
    p[0] = 2;
    p[1] = std::uint8_t(rest.size());
    put(p, 2, first);
    for (std::size_t i = 0; i < rest.size(); i++) {
        put(p, header + i * slot, rest[i].key);
        put(p, header + i * slot + 2, rest[i].child);
    }
    return p;
}

/* What an internal page holds, or nothing if these bytes are none of an index with so many pages. */
std::optional<internal> decode_internal(std::span<const std::uint8_t> bytes, std::size_t page_count)
{
    if (bytes.size() != sizeof(page) || bytes[0] != 2 || bytes[1] == 0 || bytes[1] > capacity)
        return {};
    internal in{ get(bytes, 2), {} };
    if (in.first >= page_count)
        return {};
    for (std::size_t i = 0; i < bytes[1]; i++) {
        separator s{ get(bytes, header + i * slot), get(bytes, header + i * slot + 2) };
        if (s.child >= page_count || (i > 0 && s.key <= in.rest.back().key))
            return {};
        in.rest.push_back(s);
    }
    return in;
}

/* The pages, which nobody reads but through read_page. */
struct disk {
    std::vector<page> pages;
    std::size_t reads = 0;

    /* The page with this ID, or nullptr. */
    const page *read_page(std::uint16_t id)
    {
        reads++;
        return id < pages.size() ? &pages[id] : nullptr;
    }
};

/* The leaf where the key would be, or nothing if the way to it is broken. */
static std::optional<leaf> descend(disk &d, std::uint16_t root, std::uint16_t key)
{
    std::uint16_t id = root;
    for (std::size_t steps = 0; steps < d.pages.size(); steps++) {
        const page *p = d.read_page(id);
        if (!p)
            return {};
        if (auto l = decode_leaf(*p, d.pages.size()))
            return l;
        auto in = decode_internal(*p, d.pages.size());
        if (!in)
            return {};
        auto right = std::ranges::upper_bound(in->rest, key, {}, &separator::key);
        id = right == in->rest.begin() ? in->first : std::prev(right)->child;
    }
    return {};
}

/* The records with lo <= key < hi, by increasing key. Nothing if lo > hi, or if the way is broken. */
std::optional<std::vector<record>> range(disk &d, std::uint16_t root,
                                         std::uint32_t lo, std::uint32_t hi)
{
    std::vector<record> all;
    if (lo > hi)
        return {};
    if (lo > 65535) /* no key is that large, and none can be looked up */
        return all;
    auto l = descend(d, root, std::uint16_t(lo));
    d.read_page(root); /* begins again with the first leaf */
    for (std::size_t leaves = 1; l && leaves <= d.pages.size(); leaves++) {
        for (record r : l->records) {
            if (r.key >= hi)
                return all;
            if (r.key >= lo)
                all.push_back(r);
        }
        if (l->next == no_page)
            return all;
        const page *p = d.read_page(l->next);
        l = p ? decode_leaf(*p, d.pages.size()) : std::nullopt;
    }
    return {};
}

int main()
{
    disk d{ { encode_leaf({ { 1, 2 }, { 2, 4 }, { 3, 6 } }, 1), encode_leaf({ { 4, 8 }, { 5, 10 }, { 6, 12 } }, 2),
              encode_leaf({ { 7, 14 }, { 8, 16 }, { 9, 18 } }, no_page), encode_internal(0, { { 4, 1 }, { 7, 2 } }) } };
    for (record r : *range(d, 3, 3, 7))
        std::cout << r.key << ' ';
    std::cout << "with " << d.reads << " pages read\n";
}
