The tests use this class. What it has inside is up to you.

```cpp
class Network {
public:
    /* A host without links. Nothing changes when it is known already. */
    void add_host(const std::string &name);

    /* A link in both directions. The hosts are added when they are new. */
    void add_link(const std::string &a, const std::string &b);

    /* Every host that can be reached from this one, itself included, each
       of them once. */
    std::vector<std::string> reachable(const std::string &from) const;

    /* The hosts on a path with the fewest links, from the first to the
       last. Empty when there is no path. */
    std::vector<std::string> path(const std::string &from,
                                  const std::string &to) const;
};
```

- `reachable` may return the hosts in any order, and `path` any of the shortest paths.
- From a host to itself the path is this host alone.
- A name that is not in the network reaches nothing and has no path.
- With twenty thousand hosts and as many links, each search takes at most a second.

The tests cannot see whether `reachable` goes deep first. That, the inspections you count and what `hops` prints are for you.
