The tests are in C++. They use these types, and bring sources of their own, which count the requests and sometimes fail:

```cpp
struct order { std::uint16_t id, customer; };
struct customer { std::uint16_t id, segment; };

enum class step { row, end, error };

/* Where rows come from, one at each request. */
template <class Row>
struct source {
    virtual ~source() = default;
    virtual step next(Row &row) = 0; /* a new row only with step::row */
    virtual void reset() = 0;        /* next gets the first row again */
};

/* The rows of a table, which lives longer than the scan. */
template <class Row>
class scan : public source<Row> {
    explicit scan(const std::vector<Row> &table);

/* The orders whose ID is at least minimum. */
class filter : public source<order> {
    filter(source<order> &from, std::uint16_t minimum);

/* Only the column customer of each order. */
class projection : public source<std::uint16_t> {
    explicit projection(source<order> &from);
```

- After the end, `next` returns `step::end` again and again, until `reset`.
- `reset` can come at any time. That of a filter or a projection also resets the source it reads from.
- No operator asks its source for more rows than it needs for its own next one.
- An error of a source is passed on as an error.

The next steps of the project use `order`, `customer`, `step` and `source` again. What `main` prints is up to you.
