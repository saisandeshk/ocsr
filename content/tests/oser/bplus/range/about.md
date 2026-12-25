The tests are in C++ and use this function, besides `page`, `record`, `no_page` and `disk` of the [steps before](seek.md):

```cpp
/* The records with lo <= key < hi, by increasing key. Nothing if lo > hi,
   or if the way to them is broken. */
std::optional<std::vector<record>> range(disk &d, std::uint16_t root,
                                         std::uint32_t lo, std::uint32_t hi);
```

- Both bounds go from 0 to 65536.
- An empty range is an answer: an empty vector, and not nothing.
- It fetches pages with `read_page` only, and no more of them than the way down to the first leaf and the leaves up to the first key that is too large.
- The way is broken when it comes to an ID without a page or to a page that is not valid, or when it goes on for longer than there are pages.

The experiment with the LRU cache is for you. You need your code of the step before here. Copy it into this file, or keep it in a file beside this one and include it.
