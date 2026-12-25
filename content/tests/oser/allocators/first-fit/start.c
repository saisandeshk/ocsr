#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>

struct freelist {
    int todo;
};

/* One region of this many bytes, all of it a hole. NULL without memory. */
struct freelist *freelist_new(size_t bytes)
{
    (void)bytes;
    return NULL;
}

/* size bytes at a multiple of 16, or NULL when no hole is large enough: then nothing has changed. */
void *freelist_alloc(struct freelist *f, size_t size)
{
    (void)f, (void)size;
    return NULL;
}

/* Makes a block a hole again, and one hole of all that touch each other. */
void freelist_release(struct freelist *f, void *block)
{
    (void)f, (void)block;
}

/* How many holes there are. For each of the first max it writes the size of the largest request
   that fits, in the order of their addresses. */
size_t freelist_holes(const struct freelist *f, size_t *sizes, size_t max)
{
    (void)f, (void)sizes, (void)max;
    return 0;
}

/* Releases the region with everything in it. */
void freelist_free(struct freelist *f)
{
    (void)f;
}
