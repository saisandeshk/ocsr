The tests call these functions. What is inside a `struct pool` is up to you: they only hold a pointer to one.

```c
struct connection {
    uint32_t id;
    uint64_t bytes;
};
struct pool;

/* A pool with this many slots, all unused. NULL without memory. */
struct pool *pool_new(size_t slots);

/* An unused slot for a new record, or NULL when all are in use.
   The caller fills it in. */
struct connection *pool_take(struct pool *p);

/* The record is gone. Its slot can be taken again. */
void pool_give(struct pool *p, struct connection *c);

/* Releases the pool with every slot, those in use too. */
void pool_free(struct pool *p);
```

- Only `pool_new` asks for memory.
- Taking and returning a slot do not get slower with the number of slots: 200,000 are taken and returned within a second or two.

The tests return each record once, and only to its own pool.
