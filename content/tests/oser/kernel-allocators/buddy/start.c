#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

struct buddy {
    int todo;
};

/* A region of this many pages, a power of two, all free. NULL when there is no memory. */
struct buddy *buddy_new(size_t pages)
{
    (void)pages;
    return NULL;
}

/* Grants a block with room for so many pages and returns its first page.
   -1 when no free block is large enough. */
long buddy_alloc(struct buddy *b, size_t pages)
{
    (void)b, (void)pages;
    return -1;
}

/* Takes a block back. False when no granted block starts at this page. */
bool buddy_free(struct buddy *b, long first)
{
    (void)b, (void)first;
    return false;
}

/* How many free blocks of 2^order pages there are. */
size_t buddy_free_blocks(const struct buddy *b, unsigned order)
{
    (void)b, (void)order;
    return 0;
}

void buddy_delete(struct buddy *b)
{
    (void)b;
}

int main(void)
{
    /* Eight pages: take three, and print the free blocks of each size. */
    return 0;
}
