The tests are in C++ and use this class. What it keeps in private is up to you.

```cpp
/* The latest offset of each key, by increasing key. */
class offsets {
public:
    /* No tower has more than max_height floors. The same seed gives the
       same towers. */
    explicit offsets(unsigned seed, int max_height = 16);

    void put(std::string_view key, std::uint64_t offset); /* or replace */
    std::optional<std::uint64_t> find(std::string_view key) const;

    /* Every key from `from` on, with its offset. */
    std::vector<std::pair<std::string, std::uint64_t>>
    scan(std::string_view from) const;

    std::size_t comparisons() const; /* of keys, by all calls so far */
};
```

- Keys are bytes of any value, and there can be none of them. They are ordered as `std::string` orders them.
- The bytes of `key` belong to the caller and may change after the call.
- With a height of 1 it is a plain list, and gives the same answers.
- Among 10,000 keys, a lookup with towers takes at most 100 comparisons on average.
- With the object goes all its memory, also when it has hundreds of thousands of keys.

An `offsets` is not copied. What `main` prints is up to you.
