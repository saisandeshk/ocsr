#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>

struct connection {
    uint32_t id;
    uint64_t bytes;
};

struct pool {
    int todo;
};

/* A pool with this many slots, all unused. NULL without memory. */
struct pool *pool_new(size_t slots)
{
    (void)slots;
    return NULL;
}

/* An unused slot for a new record, or NULL when all are in use. The caller fills it in. */
struct connection *pool_take(struct pool *p)
{
    (void)p;
    return NULL;
}

/* The record is gone. Its slot can be taken again. */
void pool_give(struct pool *p, struct connection *c)
{
    (void)p, (void)c;
}

/* Releases the pool with every slot, those in use too. */
void pool_free(struct pool *p)
{
    (void)p;
}

int main(void)
{
    return 0;
}
