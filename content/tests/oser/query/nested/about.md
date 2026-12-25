The tests are in C++. They use `order`, `customer`, `step` and `source` of the [scan](scan.md), and this:

```cpp
/* An order and the segment of its customer. */
struct match { std::uint16_t order, segment; };

/* A row for each order and customer with the same key. */
class nested_join : public source<match> {
public:
    nested_join(source<order> &orders, source<customer> &customers);
    step next(match &row) override;
    void reset() override;

    std::size_t comparisons() const; /* of keys, so far */
};
```

- The rows come in the order of the orders, and for each of them in the order of the customers.
- Both sources have been made or reset just now when the join gets them. It may reset `customers` as often as it likes.
- It asks for the next order only when it has compared the one before with every customer, and does no work ahead: after the first row of the example it has asked for one order and made one comparison.
- An error of either source is passed on as an error. After the end, `next` returns the end again.

What `comparisons` returns after a `reset` is not tested. The tests bring their own sources, so your scan and filter are not needed here.
