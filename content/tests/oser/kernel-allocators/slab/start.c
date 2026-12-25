#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

struct slab_counts { size_t empty, partial, full; };
struct slab_cache {
    int todo;
};

/* A cache for objects of one size and alignment, without a slab yet.
   NULL when there is no memory, or a slab has no room for an object. */
struct slab_cache *cache_new(size_t size, size_t align, size_t slab_size)
{
    (void)size, (void)align, (void)slab_size;
    return NULL;
}

/* How many objects one slab holds. */
size_t cache_per_slab(const struct slab_cache *c)
{
    (void)c;
    return 0;
}

/* Room for one object. NULL when there is no memory for a new slab. */
void *cache_alloc(struct slab_cache *c)
{
    (void)c;
    return NULL;
}

void cache_free(struct slab_cache *c, void *object)
{
    (void)c, (void)object;
}

/* How many slabs hold nothing, some objects, or as many as they can. */
struct slab_counts cache_count(const struct slab_cache *c)
{
    (void)c;
    return (struct slab_counts){0};
}

/* Gives all empty slabs back and says how many there were. */
size_t cache_shrink(struct slab_cache *c)
{
    (void)c;
    return 0;
}

/* Gives everything back, also slabs with objects in them. */
void cache_delete(struct slab_cache *c)
{
    (void)c;
}

struct loose { char a; double b; char c; };
struct tight { double b; char a, c; };

int main(void)
{
    /* How many of each fit into 4096 bytes? */
    printf("%zu and %zu bytes\n", sizeof(struct loose), sizeof(struct tight));
    return 0;
}
