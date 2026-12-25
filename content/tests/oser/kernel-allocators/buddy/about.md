The tests call these functions. What is inside a `struct buddy` is up to you: they only hold a pointer to one. Pages are numbers here, from 0, and no memory stands behind them.

```c
struct buddy;

/* A region of this many pages, a power of two, all free.
   NULL when there is no memory. */
struct buddy *buddy_new(size_t pages);

/* Grants a block with room for so many pages and returns its first page.
   -1 when no free block is large enough. */
long buddy_alloc(struct buddy *b, size_t pages);

/* Takes a block back. False when no granted block starts at this page. */
bool buddy_free(struct buddy *b, long first);

/* How many free blocks of 2^order pages there are. */
size_t buddy_free_blocks(const struct buddy *b, unsigned order);

void buddy_delete(struct buddy *b);
```

- A request is rounded up to a power of two. It takes the smallest free block that is large enough, which is halved until one half has the right size.
- A block of 2^order pages starts at a multiple of 2^order.
- Nobody can be given 0 pages, or more than the region has.
- Handing out 65,536 single pages and taking all of them back has to be done within two seconds.

The gap between the pages that were asked for and the pages that were given is for you to measure.
