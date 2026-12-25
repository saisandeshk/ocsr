#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

enum { PAGE = 4096 };

struct memory {
    int todo;
};

/* A region of this many pages, a power of two, and two sizes of objects.
   NULL when there is no memory. */
struct memory *memory_new(size_t pages, size_t small, size_t large)
{
    (void)pages, (void)small, (void)large;
    return NULL;
}

/* So many pages in a row, rounded up to a power of two. NULL when there is no such block. */
void *page_alloc(struct memory *m, size_t pages)
{
    (void)m, (void)pages;
    return NULL;
}

/* Takes them back. False when no block that page_alloc granted starts here. */
bool page_free(struct memory *m, void *first)
{
    (void)m, (void)first;
    return false;
}

/* Room for an object of one of the two sizes, or NULL. */
void *object_alloc(struct memory *m, size_t size)
{
    (void)m, (void)size;
    return NULL;
}

void object_free(struct memory *m, void *object)
{
    (void)m, (void)object;
}

/* How many pages the largest free block has. */
size_t memory_largest(const struct memory *m)
{
    (void)m;
    return 0;
}

void memory_delete(struct memory *m)
{
    (void)m;
}

int main(void)
{
    /* Leave one object in a slab and ask for the whole region. Release it, and ask again. */
    return 0;
}
