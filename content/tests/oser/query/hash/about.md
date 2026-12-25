The tests are in C++. They use `order`, `customer`, `step` and `source` of the [scan](scan.md), `match` of the [nested loops](nested.md), and this:

```cpp
/* A row for each order and customer with the same key. */
class hash_join : public source<match> {
public:
    /* hash says where a key goes. It may send different keys, or all of them,
       to the same place. */
    hash_join(source<order> &orders, source<customer> &customers,
              std::size_t (*hash)(std::uint16_t));
    step next(match &row) override;
    void reset() override;

    std::size_t built() const;       /* customers put into the table */
    std::size_t probes() const;      /* orders looked up in it */
    std::size_t comparisons() const; /* of an order's key with a stored key */
    std::size_t emitted() const;     /* rows returned */
};
```

- The rows of one order come together, in the order of the orders. Which of several customers with the same key comes first is open.
- The first request reads all customers, once. After that each request asks for no more orders than it needs.
- `hash` can return any number. How many buckets there are is up to you.
- An error of either source is passed on as an error. After the end, `next` returns the end again.

What the counters say after a `reset` is not tested, and neither is what `main` does. The comparison with nested loops, the prediction and the thousand orders are for you.
