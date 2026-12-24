The tests call these functions. What is inside a `struct probe` is up to you: they only hold a pointer to one.

```c
struct probe;

/* Empty, with this many cells, at least one. NULL when there is no memory. */
struct probe *probe_new(size_t cells);

/* The key now leads to this slot, whether it was there before or not.
   False when the table has no room for a new key. */
bool probe_put(struct probe *p, int key, int slot);

/* False when the key is not there. */
bool probe_find(const struct probe *p, int key, int *slot);
bool probe_delete(struct probe *p, int key);

void probe_free(struct probe *p);
```

- Keys and slot numbers are 0 or greater.
- A table with five cells holds five keys. When it is full, a key that is already there can still be given another slot.
- The room of a deleted key is there for a new one.
- Every call comes to an end, also in a table without a single cell that was never used.

Printing how many cells each operation looked at, and comparing the counts at different loads, is for you: the tests do not look at it.
