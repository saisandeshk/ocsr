The tests call these functions. What is inside a `struct regions` is up to you: they only hold a pointer to one.

```c
struct range {
    uint64_t start, end; /* the end is not a part of it */
};
struct regions;

/* Nothing is mapped yet. NULL without memory. */
struct regions *regions_new(void);

/* False for a range that is empty, not made of whole pages of 4096
   bytes, or overlaps one that is mapped, and without memory. */
bool regions_map(struct regions *r, uint64_t start, uint64_t end);

/* Nothing between start and end is mapped afterwards, whatever was.
   False for a range that is empty or not made of whole pages, and
   without memory for one more range. */
bool regions_unmap(struct regions *r, uint64_t start, uint64_t end);

/* The range this address is in. False when it is not mapped. */
bool regions_lookup(const struct regions *r, uint64_t address,
                    struct range *found);

/* The same with recursion. *depth is how many calls were open at once,
   the first one included. */
bool regions_lookup_recursive(const struct regions *r, uint64_t address,
                              struct range *found, size_t *depth);

/* How many ranges there are. Writes the first max of them, in order. */
size_t regions_dump(const struct regions *r, struct range *to, size_t max);

void regions_free(struct regions *r);
```

- Two ranges that touch stay two ranges.
- When a function returns false, nothing has changed.
- 100,000 ranges mapped in ascending order and a million lookups are done within two seconds. A search from the front takes far longer.
- With 1,024 ranges, `depth` is at most 12.
