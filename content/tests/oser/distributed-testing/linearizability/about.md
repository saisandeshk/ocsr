The tests call one function with the history of a key:

```cpp
struct Operation {
    int id;
    enum Kind { Put, Get } kind;
    std::string value; /* what was written, or what was read */
    long long called;
    std::optional<long long> returned; /* nothing without an answer */
};

enum class Verdict { Linearizable, Violation, Inconclusive };

struct Decision {
    Verdict verdict;
    std::vector<int> order; /* the ids, when it is linearizable */
};

/* The key holds `initial` before the first operation. */
Decision linearize(const std::string &initial,
                   const std::vector<Operation> &history);
```

- `called` and `returned` are times. No two of them are the same. The operations can come in any order.
- `order` has every operation that was answered. When there are several right orders, any of them will do.
- An operation without an answer may have happened at any time after its call, or never. In `order` it may be there or not, but the order has to be right with it. The `value` of a `Get` without an answer means nothing.
- With more than eight operations the verdict is `Inconclusive`, whatever they are.

How you record a history and print a failing one is up to you. The last step uses this function again, so it pays to keep the types in a header.
