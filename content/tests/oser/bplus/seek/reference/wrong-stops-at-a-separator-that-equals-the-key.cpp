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
        for (separator s : in->rest)
            if (s.key == key)
                return leaf{ { { s.key, s.child } }, no_page };
        auto right = std::ranges::upper_bound(in->rest, key, {}, &separator::key);
        id = right == in->rest.begin() ? in->first : std::prev(right)->child;
    }
    return {};
}

enum class outcome { found, missing, broken };

/* Looks a key up, and writes its value when it is found. */
outcome find(disk &d, std::uint16_t root, std::uint16_t key, std::uint16_t &value)
{
    auto l = descend(d, root, key);
    if (!l)
        return outcome::broken;
    auto at = std::ranges::lower_bound(l->records, key, {}, &record::key);
    if (at == l->records.end() || at->key != key)
        return outcome::missing;
    value = at->value;
    return outcome::found;
}

int main()
{
    disk d{ { encode_leaf({ { 2, 20 }, { 4, 40 } }, 1), encode_leaf({ { 6, 60 }, { 8, 80 } }, 2),
              encode_leaf({ { 11, 110 }, { 13, 130 } }, no_page), encode_internal(0, { { 6, 1 }, { 11, 2 } }) } };
    for (std::uint16_t key : { 6, 5 }) {
        std::uint16_t value;
        d.reads = 0;
        if (find(d, 3, key, value) == outcome::found)
            std::cout << key << " has the value " << value;
        else
            std::cout << key << " is missing";
        std::cout << ", " << d.reads << " pages read\n";
    }
}
