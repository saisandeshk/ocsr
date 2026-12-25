The tests are in C++ and use these two classes. What they keep in private is up to you.

```cpp
/* A Bloom filter over keys that stay as they are. */
class maybe {
public:
    /* bits and positions (of each key) are at least 1. */
    maybe(const std::vector<std::string> &keys, std::size_t bits,
          int positions);

    /* false: certainly not one of the keys. true: possibly one. */
    bool has(std::string_view key) const;
};

struct counts {
    std::size_t found = 0;           /* lookups of keys that are there */
    std::size_t avoided = 0;         /* absent, as the filter said */
    std::size_t false_positives = 0; /* absent, as only the index said */

    double false_positive_rate() const;
};

/* A compacted segment: an exact index, and a filter in front of it. */
class segment {
public:
    segment(std::map<std::string, std::string> index, std::size_t bits,
            int positions);

    std::optional<std::string> find(std::string_view key);
    counts so_far() const; /* of all calls of find */
};
```

- `false_positive_rate` is the share of false positives among the lookups of absent keys, and 0 when there were none.
- Keys are bytes of any value, and there can be none of them.
- `bits` does not have to be a multiple of 8 or of anything else.
- With 16 bits for each key and 4 positions, at most 2 of 100 absent keys may pass. That leaves a lot of room for a hash that is not perfect.
- The same key gets the same answer each time.

Which two sizes you compare, and what `main` prints about them, is up to you.
