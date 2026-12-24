#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

struct store {
    int todo;
};

/* Empty, with this many slots. NULL when there is no memory. */
struct store *store_new(size_t slots)
{
    (void)slots;
    return NULL;
}

/* Puts a record into a free slot and returns its number, from 0. -1 when every slot is taken. */
long store_add(struct store *s, int record)
{
    (void)s, (void)record;
    return -1;
}

/* False when this slot holds no record, or there is no such slot. */
bool store_get(const struct store *s, long handle, int *record)
{
    (void)s, (void)handle, (void)record;
    return false;
}

bool store_remove(struct store *s, long handle)
{
    (void)s, (void)handle;
    return false;
}

void store_free(struct store *s)
{
    (void)s;
}

int main(void)
{
    /* Two slots: add A and B, remove A, add C. */
    return 0;
}
