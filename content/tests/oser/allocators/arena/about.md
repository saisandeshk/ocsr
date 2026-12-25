The tests call these functions. What is inside a `struct arena` is up to you: they only hold a pointer to one.

```c
struct arena;

/* An arena with this many bytes to hand out. NULL without memory. */
struct arena *arena_new(size_t capacity);

/* The next size bytes that begin at a multiple of alignment, which is
   a power of two. NULL when they do not fit: then nothing has changed. */
void *arena_alloc(struct arena *a, size_t size, size_t alignment);

/* A checkpoint, and the way back to it. */
size_t arena_mark(const struct arena *a);
void arena_rewind(struct arena *a, size_t mark);

/* Back to the empty arena. */
void arena_reset(struct arena *a);

/* Releases the arena and all that was handed out from it. */
void arena_free(struct arena *a);
```

- The bytes are handed out from the first to the last. Only they and the padding before them count against the capacity.
- The first byte is at a multiple of 8, as it is when the block comes from `malloc`.
- An alignment can be larger than that of the block: 4096, for instance.
- Only `arena_new` asks for memory.

Later steps use this file, and a `main` in it would be in their way: try it from another file.

The tests never ask for 0 bytes. They return to checkpoints in reverse order.
