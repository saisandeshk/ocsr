The tests are in C++. They use `step` and `source` of the [scan](scan.md), `match` of the [nested loops](nested.md), and these two, which give the same answer in different ways:

```cpp
struct group { std::uint16_t segment; std::uint64_t count; };

/* Keeps a counter for each segment. */
class group_count : public source<group> {
public:
    explicit group_count(source<match> &from);

/* Sorts the segments first, then counts neighbors that are equal. */
class sorted_count : public source<group> {
public:
    explicit sorted_count(source<match> &from);
```

- The groups come by increasing segment, each once.
- The first request reads all matches, and the later ones read no more. If the source has an error, that is the answer to the first request, and there is no group.
- After the end, `next` returns the end again. `reset` also resets the source, and then everything is counted anew.

That the counter of a segment cannot overflow is not tested: it would take too many rows. The tests bring their own matches, so your join is not needed here.
