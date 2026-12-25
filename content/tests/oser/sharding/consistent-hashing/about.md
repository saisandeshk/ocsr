The tests use this class and call these two functions. What the class has inside is up to you.

```cpp
class Ring {
public:
    /* Puts a token of a shard at a position.
       False when there is a token already: then nothing changes. */
    bool add(std::uint64_t position, const std::string &shard);

    /* The shard of the first token at or above a position, or of the lowest
       token when none is above. Empty when there is no token at all. */
    std::string owner(std::uint64_t position) const;
};

/* Where a key lies on the ring: always the same for the same key. */
std::uint64_t place(std::string_view key);

/* How many of these positions have one owner in a and another in b. */
std::size_t moved(const Ring &a, const Ring &b,
                  const std::vector<std::uint64_t> &positions);
```

- A shard can have any number of tokens, and they can be added in any order.
- The ring is as large as 64 bits: 0 comes after 18,446,744,073,709,551,615.
- `place` spreads ten thousand keys over the whole ring, so that no sixteenth of it stays nearly empty.
- With ten thousand tokens, a million positions have to be looked up within two seconds.

`std::hash` may give another number with another compiler, so it is no stable hash. The tests cannot see that. They also leave the comparison with a remainder to you.
