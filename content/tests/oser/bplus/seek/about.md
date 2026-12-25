The tests are in C++ and use these types and functions, besides `page`, `record` and `no_page` of the [step before](page.md):

```cpp
/* A key that divides two subtrees: the smallest one in child. */
struct separator { std::uint16_t key, child; };
struct internal {
    std::uint16_t first; /* the child with the keys below all separators */
    std::vector<separator> rest;
};

/* An internal page with one to four separators, by increasing key. */
page encode_internal(std::uint16_t first, const std::vector<separator> &rest);

/* What an internal page holds, or nothing if these bytes are none of an
   index with so many pages. */
std::optional<internal> decode_internal(std::span<const std::uint8_t> bytes,
                                        std::size_t page_count);

struct disk {
    std::vector<page> pages;
    std::size_t reads = 0; /* how often read_page was called */

    const page *read_page(std::uint16_t id); /* nullptr: no such page */
};

enum class outcome { found, missing, broken };

/* Looks a key up, and writes its value when it is found. */
outcome find(disk &d, std::uint16_t root, std::uint16_t key,
             std::uint16_t &value);
```

- `find` is `broken` when the way down comes to an ID without a page or to a page that is not valid, or when it is longer than there are pages.
- The pages of a tree can lie on the disk in any order.
- The root can be a leaf.

You need your leaf page here. Copy its code into this file, or keep it in a file beside this one and include it.
