#include <algorithm>
#include <array>
#include <cstddef>
#include <cstdint>
#include <iostream>
#include <iterator>
#include <optional>
#include <span>
#include <utility>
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

/* An index as it lies on the disk: its pages, and the ID of the root, which no page tells. */
struct image {
    std::vector<page> pages;
    std::uint16_t root;
};

/* A finished subtree, for the level above it. */
struct subtree {
    std::uint16_t id, minimum;
};

/* The sizes of the fewest groups that hold n things with `most` in each: as even as possible, the larger ones first. */
static std::vector<std::size_t> groups(std::size_t n, std::size_t most)
{
    std::size_t count = std::max<std::size_t>(1, (n + most - 1) / most);
    std::vector<std::size_t> sizes(count, n / count);
    for (std::size_t i = 0; i < n % count; i++)
        sizes[count - 1 - i]++;
    return sizes;
}

/* Builds the index level by level, from the leaves up. Nothing if the keys do not increase. */
std::optional<image> build(const std::vector<record> &records)
{
    for (std::size_t i = 1; i < records.size(); i++)
        if (records[i].key <= records[i - 1].key)
            return {};

    image im{};
    std::vector<subtree> level;
    auto from = records.begin();
    const std::vector<std::size_t> leaves = groups(records.size(), capacity);
    for (std::size_t i = 0; i < leaves.size(); i++) {
        std::vector<record> some(from, from + std::ptrdiff_t(leaves[i]));
        from += std::ptrdiff_t(leaves[i]);
        std::uint16_t id = std::uint16_t(im.pages.size());
        level.push_back({ id, some.empty() ? std::uint16_t(0) : some[0].key });
        im.pages.push_back(encode_leaf(some, i + 1 < leaves.size() ? std::uint16_t(id + 1) : no_page));
    }
    while (level.size() > 1) {
        std::vector<subtree> above;
        auto child = level.begin();
        for (std::size_t size : groups(level.size(), capacity + 1)) {
            std::vector<separator> rest;
            for (auto c = child + 1; c != child + std::ptrdiff_t(size); ++c)
                rest.push_back({ c->minimum, c->id });
            above.push_back({ std::uint16_t(im.pages.size()), child->minimum });
            im.pages.push_back(encode_internal(child->id, rest));
            child += std::ptrdiff_t(size);
        }
        level = std::move(above);
    }
    im.root = level[0].id;
    return im;
}

int main()
{
    int count;
    std::cin >> count;
    std::vector<record> records;
    for (int key = 1; key <= count; key++)
        records.push_back({ std::uint16_t(key), std::uint16_t(2 * key) });
    image im = *build(records);
    disk d{ im.pages };
    descend(d, im.root, 1); /* reads one page of each level */
    std::cout << im.pages.size() << ' ' << d.reads << '\n';
}
