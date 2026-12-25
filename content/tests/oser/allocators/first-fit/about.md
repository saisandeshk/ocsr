The tests call these functions. What is inside a `struct freelist` is up to you: they only hold a pointer to one.

```c
struct freelist;

/* One region of this many bytes, all of it a hole. NULL without memory. */
struct freelist *freelist_new(size_t bytes);

/* size bytes at a multiple of 16, or NULL when no hole is large enough:
   then nothing has changed. */
void *freelist_alloc(struct freelist *f, size_t size);

/* Makes a block a hole again, and one hole of all that touch each other. */
void freelist_release(struct freelist *f, void *block);

/* How many holes there are. For each of the first max it writes the size
   of the largest request that fits, in the order of their addresses. */
size_t freelist_holes(const struct freelist *f, size_t *sizes, size_t max);

/* Releases the region with everything in it. */
void freelist_free(struct freelist *f);
```

- The first hole is the one with the lowest address. A request gets its beginning, and the rest stays a hole.
- Your bookkeeping lives in the region too. The tests leave room for 128 bytes with each block, rounding included.
- Only `freelist_new` asks for memory.

How you print the holes is up to you. Later steps use this file, and a `main` in it would be in their way: try it from another file.

The tests never ask for 0 bytes, and they release each block once.
