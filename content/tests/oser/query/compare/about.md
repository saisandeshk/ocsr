The tests come in two parts. The first is in C++ and runs each plan, with tables of any size. It uses `order`, `customer`, `match` and `group` of the steps before, and this:

```cpp
/* What a plan returned, and what it did for that. */
struct result {
    std::vector<match> matches;  /* in any order */
    std::vector<group> groups;   /* by increasing segment */
    std::size_t comparisons = 0; /* of keys, by the nested loops */
    std::size_t built = 0, probes = 0; /* by the hash join */
    std::size_t pages = 0;       /* asked for by the lookups in the index */
};

result nested_plan(const std::vector<order> &orders,
                   const std::vector<customer> &customers,
                   std::uint16_t minimum);
result hash_plan(/* the same */);

/* Nothing when two customers have the same ID. */
std::optional<result> index_plan(/* the same */);
```

- Each plan filters the orders before it joins them.
- The tables can have their rows in any order. The other two plans also work when customers share an ID.
- `pages` does not count what building the index takes.
- The numbers of the other plans are not looked at: a hash join may leave `pages` at 0.

The second part starts the program and checks what the exercise says about its input and output. The plan tree and the measurements are for you to read.

You need your code of the steps before here, and the [B+ tree](../bplus/check.md). Copy it, or keep it in files beside this one and include them.
