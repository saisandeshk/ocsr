The tests are in C++ and use these types and functions:

```cpp
using page = std::array<std::uint8_t, 20>;
constexpr std::uint16_t no_page = 65535; /* the link of the last leaf */

struct record { std::uint16_t key, value; };
struct leaf {
    std::vector<record> records;
    std::uint16_t next; /* the leaf to the right, or no_page */
};

/* A leaf with these records: at most four, by increasing key. */
page encode_leaf(const std::vector<record> &records, std::uint16_t next);

/* What a leaf holds, or nothing if these bytes are no leaf of an index
   with so many pages. */
std::optional<leaf> decode_leaf(std::span<const std::uint8_t> bytes,
                                std::size_t page_count);
```

- `decode_leaf` gets bytes from anywhere: there can be too few or too many of them, and each can have any value.
- It accepts zero to four records, because it cannot know whether the leaf is the root.
- What it says to slots that are not used but not zero either is up to you.

The next steps of the project use these types and functions again.
