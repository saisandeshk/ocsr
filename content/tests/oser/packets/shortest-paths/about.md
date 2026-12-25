The tests use this struct and this class. What the class has inside is up to you.

```cpp
struct Route {
    std::int64_t delay;            /* of all links together */
    std::vector<std::string> path; /* from the first host to the last */
    std::string first_hop;         /* the second host of the path */
};

class Network {
public:
    /* A host without links. Nothing changes when it is known already. */
    void add_host(const std::string &name);

    /* A link in both directions. The hosts are added when they are new.
       Throws std::invalid_argument when the delay is negative. */
    void add_link(const std::string &a, const std::string &b,
                  std::int64_t delay);

    /* A route with the smallest delay, or nothing when there is none. */
    std::optional<Route> cheapest(const std::string &from,
                                  const std::string &to) const;
};
```

- When several routes have the smallest delay, any of them is right.
- A host reaches itself with a delay of 0. That path has one host, and `first_hop` is empty.
- Two hosts can have several links. A link that was refused is not there.
- A path whose delays add up to more than a `std::int64_t` can hold is no route.
- A name that is not in the network has no route.

The comparison with the path of the fewest links, and the one of the table with the priority queue, are for you.
