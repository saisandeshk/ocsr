The tests use this class. What it has inside is up to you.

```cpp
class Groups {
public:
    /* So many hosts, numbered from 0, each in a group of its own. */
    explicit Groups(std::size_t hosts);

    /* A new link between two hosts. True when it made one group out of
       two. */
    bool link(std::size_t a, std::size_t b);

    /* Whether two hosts are in the same group. */
    bool connected(std::size_t a, std::size_t b);

    /* How many groups there are now. */
    std::size_t count() const;
};
```

- The same link can come again, and a host can be linked to itself.
- Links come in any order, also in the worst one for trees that nobody keeps flat: 60,000 of them take at most two seconds.

What `groups` prints, the comparison with a traversal and the numbers of parent hops before and after are for you.
