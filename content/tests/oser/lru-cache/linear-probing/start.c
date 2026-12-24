#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>

struct probe {
    int todo;
};

/* Empty, with this many cells, at least one. NULL when there is no memory. */
struct probe *probe_new(size_t cells)
{
    (void)cells;
    return NULL;
}

/* The key now leads to this slot, whether it was there before or not.
   False when the table has no room for a new key. */
bool probe_put(struct probe *p, int key, int slot)
{
    (void)p, (void)key, (void)slot;
    return false;
}

/* False when the key is not there. */
bool probe_find(const struct probe *p, int key, int *slot)
{
    (void)p, (void)key, (void)slot;
    return false;
}

bool probe_delete(struct probe *p, int key)
{
    (void)p, (void)key;
    return false;
}

void probe_free(struct probe *p)
{
    (void)p;
}

int main(void)
{
    /* Five cells: put 4, 9 and 14, delete 4, find 14. */
    return 0;
}
