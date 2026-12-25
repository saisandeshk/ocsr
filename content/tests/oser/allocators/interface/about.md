The tests call these functions, and hand your array an allocator of their own as well:

```c
struct allocator_ops {
    /* Only when alignment is a power of two that it supports, and bytes is
       not 0. NULL when it cannot: then nothing has changed. */
    void *(*allocate)(void *context, size_t bytes, size_t alignment);

    /* NULL when only the owner can release, everything at once. */
    void (*release)(void *context, void *block);
};
struct allocator {
    const struct allocator_ops *ops;
    void *context;
};

struct allocator arena_allocator(struct arena *a);
struct allocator freelist_allocator(struct freelist *f);

struct array {
    unsigned char *bytes;
    size_t length, capacity;
    struct allocator from;
};

/* False when there is no room for the first four bytes. */
bool array_init(struct array *a, struct allocator from);

/* False when it has to grow and cannot: then the array is as it was. */
bool array_push(struct array *a, unsigned char byte);

/* Gives back what the allocator takes back. */
void array_free(struct array *a);
```

- The array asks for 4 bytes, then for 8, 16 and so on, with the alignment of a pointer.
- `struct arena` and `struct freelist` come from [the arena](05b.md) and [the free list](05d.md). `arena.c` and `first-fit.c` in the same folder become part of the program by themselves. Declare their functions, or include a header of yours.

They also run your program as in the examples of the exercise. A text of at most four bytes needs no second request, so with `--fail-second` it is printed as usual. The count of releases is for you to print where you like, but not on standard output.
