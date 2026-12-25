#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

struct slab_counts { size_t empty, partial, full; };
enum fill { EMPTY, PARTIAL, FULL, FILLS };

/* At the start of every slab. The slots come after it. */
struct slab {
    struct slab *prev, *next; /* in the list of slabs that are as full as this one */
    void *free; /* the first free slot, which holds the address of the next one */
    size_t used;
};

struct slab_cache {
    size_t slot; /* bytes from one slot to the next */
    size_t first; /* where in a slab the first slot is */
    size_t per_slab;
    size_t slab_size;
    struct slab *list[FILLS];
    size_t count[FILLS];
};

static inline size_t round_up(size_t n, size_t to)
{
    return (n + to - 1) / to * to;
}

/* A slab starts at a multiple of its own size, so every address in it leads back to it. */
static inline struct slab *slab_of(const struct slab_cache *c, const void *object)
{
    return (struct slab *)((uintptr_t)object / c->slab_size * c->slab_size);
}

static enum fill fill_of(const struct slab_cache *c, const struct slab *s)
{
    return s->used == 0 ? EMPTY : s->used == c->per_slab ? FULL : PARTIAL;
}

static void enter(struct slab_cache *c, struct slab *s)
{
    enum fill at = fill_of(c, s);
    s->prev = NULL;
    s->next = c->list[at];
    if (s->next)
        s->next->prev = s;
    c->list[at] = s;
    c->count[at]++;
}

static void leave(struct slab_cache *c, struct slab *s)
{
    enum fill at = fill_of(c, s);
    if (s->prev)
        s->prev->next = s->next;
    else
        c->list[at] = s->next;
    if (s->next)
        s->next->prev = s->prev;
    c->count[at]--;
}

struct slab_cache *cache_new(size_t size, size_t align, size_t slab_size)
{
    /* A free slot holds a pointer, so it needs the room and the alignment of one. */
    if (align < _Alignof(void *))
        align = _Alignof(void *);
    if (size < sizeof(void *))
        size = sizeof(void *);
    size_t first = round_up(sizeof(struct slab), align);
    if (size > slab_size || first + round_up(size, align) > slab_size)
        return NULL;
    struct slab_cache *c = calloc(1, sizeof *c);
    if (!c)
        return NULL;
    c->slot = round_up(size, align);
    c->first = first;
    c->per_slab = (slab_size - first) / c->slot;
    c->slab_size = slab_size;
    return c;
}

size_t cache_per_slab(const struct slab_cache *c)
{
    return c->per_slab;
}

static struct slab *slab_new(struct slab_cache *c)
{
    struct slab *s = aligned_alloc(c->slab_size, c->slab_size);
    if (!s)
        return NULL;
    s->used = 0;
    s->free = NULL;
    for (size_t i = c->per_slab; i-- > 0;) {
        void **slot = (void **)((char *)s + c->first + i * c->slot);
        *slot = s->free;
        s->free = slot;
    }
    enter(c, s);
    return s;
}

void *cache_alloc(struct slab_cache *c)
{
    struct slab *s = c->list[PARTIAL] ? c->list[PARTIAL] : c->list[EMPTY];
    if (!s && !(s = slab_new(c)))
        return NULL;
    leave(c, s);
    void **slot = s->free;
    s->free = *slot;
    s->used++;
    enter(c, s);
    return slot;
}

void cache_free(struct slab_cache *c, void *object)
{
    struct slab *s = slab_of(c, object);
    leave(c, s);
    *(void **)object = s->free;
    s->free = object;
    if (s->used == c->per_slab) { /* once full, it stays with the full ones */
        enter(c, s);
        return;
    }
    s->used--;
    enter(c, s);
}

struct slab_counts cache_count(const struct slab_cache *c)
{
    return (struct slab_counts){c->count[EMPTY], c->count[PARTIAL], c->count[FULL]};
}

static size_t give_back(struct slab_cache *c, enum fill at)
{
    size_t n = 0;
    for (struct slab *s; (s = c->list[at]); n++) {
        leave(c, s);
        free(s);
    }
    return n;
}

size_t cache_shrink(struct slab_cache *c)
{
    return give_back(c, EMPTY);
}

void cache_delete(struct slab_cache *c)
{
    if (!c)
        return;
    for (int at = 0; at < FILLS; at++)
        give_back(c, at);
    free(c);
}

struct loose { char a; double b; char c; };
struct tight { double b; char a, c; };

static void show(const char *name, size_t size, size_t align)
{
    struct slab_cache *c = cache_new(size, align, 4096);
    if (!c)
        return;
    for (int i = 0; i < 200; i++)
        cache_alloc(c);
    struct slab_counts n = cache_count(c);
    printf("%s: %zu bytes, %zu in a slab, 200 fill %zu slabs and part of %zu\n", name, size, cache_per_slab(c), n.full, n.partial);
    cache_delete(c);
}

int main(void)
{
    show("loose", sizeof(struct loose), _Alignof(struct loose));
    show("tight", sizeof(struct tight), _Alignof(struct tight));
    return 0;
}
