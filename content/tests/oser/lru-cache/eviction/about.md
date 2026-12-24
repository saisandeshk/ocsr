The tests call these functions. What is inside a `struct lru` is up to you: they only hold a pointer to one.

```c
struct lru;
struct lru_counts { long hits, misses, evictions; };

/* Empty, with room for this many records, at least one.
   NULL when there is no memory. */
struct lru *lru_new(size_t capacity);

/* Adds the key or gives it a new value.
   False when there is no memory: then nothing has changed. */
bool lru_put(struct lru *c, const char *key, int value);

/* False when the key is not there. */
bool lru_get(struct lru *c, const char *key, int *value);
bool lru_delete(struct lru *c, const char *key);

struct lru_counts lru_counts(const struct lru *c);
void lru_free(struct lru *c);
```

- A key is as long as it likes to be. The caller reuses its buffer.
- Every `lru_get` is a hit or a miss. `lru_put` and `lru_delete` are neither, and deleting a record is no eviction.
- With 50,000 records, 200,000 operations are done within two seconds. Walking through the list to find a key takes far longer.

They also run your program as `./lru <capacity>`. It reads one command per line, `put <key> <value>`, `get <key>` or `delete <key>`. For each `get` it prints the value, or `miss`. At the end of its input it prints the three counts:

```console
$ printf 'put a 1\nput b 2\nget a\nput c 3\nget b\n' | ./lru 2
1
miss
hits 1
misses 1
evictions 1
```

Replaying one trace against both of your indexes is for you. The tests check whichever index the cache uses.
