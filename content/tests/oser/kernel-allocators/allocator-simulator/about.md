The tests call these functions. What is inside a `struct memory` is up to you: they only hold a pointer to one. You can use your files of the steps before, or start from copies of them.

```c
struct memory;

/* A region of this many pages, a power of two, and two sizes of objects.
   NULL when there is no memory. */
struct memory *memory_new(size_t pages, size_t small, size_t large);

/* So many pages in a row, rounded up to a power of two.
   NULL when there is no such block. */
void *page_alloc(struct memory *m, size_t pages);

/* Takes them back.
   False when no block that page_alloc granted starts here. */
bool page_free(struct memory *m, void *first);

/* Room for an object of one of the two sizes, or NULL. */
void *object_alloc(struct memory *m, size_t size);
void object_free(struct memory *m, void *object);

/* How many pages the largest free block has. */
size_t memory_largest(const struct memory *m);

void memory_delete(struct memory *m);
```

- A page has 4096 bytes. The region is one piece of memory that starts at a multiple of 4096, for example from `aligned_alloc`. What you note down about its pages lies elsewhere, so that all of them can be handed out.
- A slab is one page of the region, and up to 256 bytes of it may be yours. Both sizes are multiples of 8 and at most 512.
- An empty slab may be kept. But before a request fails, for pages or for an object, all empty slabs have gone back to the pages.
- `object_free` only gets objects that are in use. `page_free` may get any address.

What you print about requests, rounding and failures is for you to read.
