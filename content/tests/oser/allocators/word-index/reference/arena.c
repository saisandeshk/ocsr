#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>

struct arena {
    unsigned char *base;
    size_t capacity, used;
};

struct arena *arena_new(size_t capacity)
{
    struct arena *a = malloc(sizeof *a);
    unsigned char *base = malloc(capacity);
    if (a == NULL || base == NULL) {
        free(a);
        free(base);
        return NULL;
    }
    *a = (struct arena){ base, capacity, 0 };
    return a;
}

void *arena_alloc(struct arena *a, size_t size, size_t alignment)
{
    /* The address has to be aligned. The block may begin anywhere, so the offset says nothing about it. */
    uintptr_t next = (uintptr_t)(a->base + a->used);
    size_t padding = (alignment - next % alignment) % alignment;
    size_t left = a->capacity - a->used;
    if (padding > left || size > left - padding) {
        return NULL;
    }
    void *p = a->base + a->used + padding;
    a->used += padding + size;
    return p;
}

size_t arena_mark(const struct arena *a)
{
    return a->used;
}

void arena_rewind(struct arena *a, size_t mark)
{
    a->used = mark;
}

void arena_reset(struct arena *a)
{
    a->used = 0;
}

void arena_free(struct arena *a)
{
    free(a->base);
    free(a);
}
