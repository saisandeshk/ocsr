This step uses your record reader. Copy it into this file. `failure` is the type of [the record parser](08d.md). The tests use the following:

```cpp
/* What can be called with a payload. The result is not used. */
template <class V>
concept record_visitor = /* yours */;

/* Calls visit with each complete payload. Returns the failure at which it
   stopped, or nothing after a clean end. */
template <record_visitor V>
std::optional<failure> visit_records(std::span<const std::byte> input,
                                     V &&visit);

/* The same with a visitor that can be exchanged while the program runs. */
class record_parser {
public:
    using visitor = std::function<void(std::span<const std::byte>)>;

    explicit record_parser(visitor v);
    void set_visitor(visitor v);
    std::optional<failure> parse(std::span<const std::byte> input);
};
```

- `visit_records` calls the visitor that it is given, not a copy of it: a visitor that counts in its own members has the count afterwards. It also takes visitors that can only be moved.
- What cannot be called with a payload is refused by the constraint, so `visit_records` with it is no valid expression.
- The parser owns its visitor. An empty `std::function` throws `std::bad_function_call` when a record comes.

The comparison of the generated calls and of the sizes is for you. What `main` does is up to you.
