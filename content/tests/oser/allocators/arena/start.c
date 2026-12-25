#include <stddef.h>
#include <stdlib.h>

struct arena {
    int todo;
};

/* An arena with this many bytes to hand out. NULL without memory. */
struct arena *arena_new(size_t capacity)
{
    (void)capacity;
    return NULL;
}

/* The next size bytes that begin at a multiple of alignment, which is a power of two.
   NULL when they do not fit: then nothing has changed. */
void *arena_alloc(struct arena *a, size_t size, size_t alignment)
{
    (void)a, (void)size, (void)alignment;
    return NULL;
}

/* A checkpoint: what is handed out from now on can be taken back with arena_rewind. */
size_t arena_mark(const struct arena *a)
{
    (void)a;
    return 0;
}

void arena_rewind(struct arena *a, size_t mark)
{
    (void)a, (void)mark;
}

/* Back to the empty arena. */
void arena_reset(struct arena *a)
{
    (void)a;
}

/* Releases the arena and all that was handed out from it. */
void arena_free(struct arena *a)
{
    (void)a;
}
