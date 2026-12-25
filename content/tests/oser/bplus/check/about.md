The tests are in C++ and use this class, besides `page`, `record` and `no_page` of the [first step](page.md):

```cpp
/* An index that was found to be valid when it was opened. */
class bplus_index {
public:
    /* Nothing if these pages, with this root, are not a valid index. */
    static std::optional<bplus_index> open(std::vector<page> pages,
                                           std::uint16_t root);

    /* The value of a key, or nothing. */
    std::optional<std::uint16_t> find(std::uint16_t key);

    /* The records with lo <= key < hi; none if lo > hi. */
    std::vector<record> range(std::uint32_t lo, std::uint32_t hi);

    /* How many pages find and range have asked for since it was opened. */
    std::size_t requests() const;
};
```

- `open` gets pages from anywhere, not only from your builder. It accepts every index that keeps the rules of the format, whether it is packed as yours or not, and wherever its pages lie.
- It refuses everything else: a page that is not valid, too few records or children outside the root, a separator that is not the smallest key on its right, leaves of different depth, a page that belongs to the tree twice or not at all, and links that do not lead from leaf to leaf and end there.

You need your code of the steps before here. Copy it into this file, or keep it in files beside this one and include them. The comparison of your builder with a linear scan is for you.
