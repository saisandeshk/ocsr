#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

enum { PAGE = 4096, ORDERS = 48, NONE = -1 };
enum fill { EMPTY, PARTIAL, FULL, FILLS };

/* ── Pages ── */

/* One per page. Only the entry of a block's first page says anything about the block. */
struct page {
    enum { INSIDE, FREE, GRANTED, SLAB } state;
    unsigned order;
    long prev, next; /* neighbors in the list of free blocks of this order */
};

/* At the start of every page that holds objects. */
struct slab {
    struct cache *cache;
    struct slab *prev, *next; /* in the list of slabs that are as full as this one */
    void *free; /* the first free slot, which holds the address of the next one */
    size_t used;
};

struct cache {
    size_t size, per_slab;
    struct slab *list[FILLS];
};

struct memory {
    char *base;
    size_t pages;
    unsigned top; /* the order of the whole region */
    long free[ORDERS]; /* the first free block of each order */
    struct cache cache[2];
    struct page page[];
};

static void block_push(struct memory *m, long first, unsigned order)
{
    m->page[first] = (struct page){FREE, order, NONE, m->free[order]};
    if (m->free[order] != NONE)
        m->page[m->free[order]].prev = first;
    m->free[order] = first;
}

static void block_take(struct memory *m, long first)
{
    struct page *p = &m->page[first];
    if (p->prev != NONE)
        m->page[p->prev].next = p->next;
    else
        m->free[p->order] = p->next;
    if (p->next != NONE)
        m->page[p->next].prev = p->prev;
    p->state = INSIDE;
}

static long block_alloc(struct memory *m, size_t pages)
{
    unsigned want = 0;
    while ((size_t)1 << want < pages)
        want++;
    unsigned order = want;
    while (order <= m->top && m->free[order] == NONE)
        order++;
    if (order > m->top)
        return NONE;
    long first = m->free[order];
    block_take(m, first);
    while (order > want) {
        order--;
        block_push(m, first + (1L << order), order);
    }
    m->page[first].order = want;
    return first;
}

static void block_free(struct memory *m, long first)
{
    unsigned order = m->page[first].order;
    m->page[first].state = INSIDE;
    for (; order < m->top; order++) {
        long buddy = first ^ 1L << order;
        if (m->page[buddy].state != FREE || m->page[buddy].order != order)
            break;
        block_take(m, buddy);
        first &= ~(1L << order);
    }
    block_push(m, first, order);
}

/* ── Slabs ── */

static enum fill fill_of(const struct slab *s)
{
    return s->used == 0 ? EMPTY : s->used == s->cache->per_slab ? FULL : PARTIAL;
}

static void enter(struct slab *s)
{
    struct slab **list = &s->cache->list[fill_of(s)];
    s->prev = NULL;
    s->next = *list;
    if (s->next)
        s->next->prev = s;
    *list = s;
}

static void leave(struct slab *s)
{
    if (s->prev)
        s->prev->next = s->next;
    else
        s->cache->list[fill_of(s)] = s->next;
    if (s->next)
        s->next->prev = s->prev;
}

static long page_of(const struct memory *m, const void *address)
{
    return (long)(((const char *)address - m->base) / PAGE);
}

/* Gives every empty slab back to the pages. False when there was none. */
static bool reclaim(struct memory *m)
{
    bool any = false;
    for (int i = 0; i < 2; i++)
        for (struct slab *s; (s = m->cache[i].list[EMPTY] ? m->cache[i].list[EMPTY] : m->cache[i].list[PARTIAL]); any = true) {
            leave(s);
            block_free(m, page_of(m, s));
        }
    return any;
}

/* A block of pages for either purpose. Empty slabs go back only when it cannot be had otherwise. */
static long pages_for(struct memory *m, size_t pages, int purpose)
{
    if (pages == 0 || pages > m->pages)
        return NONE;
    long first = block_alloc(m, pages);
    if (first == NONE && reclaim(m))
        first = block_alloc(m, pages);
    if (first != NONE)
        m->page[first].state = purpose;
    return first;
}

/* ── What others call ── */

struct memory *memory_new(size_t pages, size_t small, size_t large)
{
    struct memory *m = calloc(1, sizeof *m + pages * sizeof m->page[0]);
    if (!m)
        return NULL;
    m->base = aligned_alloc(PAGE, pages * PAGE);
    if (!m->base) {
        free(m);
        return NULL;
    }
    m->pages = pages;
    while ((size_t)1 << m->top < pages)
        m->top++;
    for (int order = 0; order < ORDERS; order++)
        m->free[order] = NONE;
    block_push(m, 0, m->top);
    m->cache[0].size = small;
    m->cache[1].size = large;
    for (int i = 0; i < 2; i++)
        m->cache[i].per_slab = (PAGE - sizeof(struct slab)) / m->cache[i].size;
    return m;
}

void *page_alloc(struct memory *m, size_t pages)
{
    long first = pages_for(m, pages, GRANTED);
    return first == NONE ? NULL : m->base + first * PAGE;
}

bool page_free(struct memory *m, void *first)
{
    uintptr_t offset = (uintptr_t)first - (uintptr_t)m->base; /* far too large for an address before the region */
    if (offset >= m->pages * PAGE || offset % PAGE || m->page[offset / PAGE].state != GRANTED)
        return false;
    block_free(m, (long)(offset / PAGE));
    return true;
}

void *object_alloc(struct memory *m, size_t size)
{
    struct cache *c = &m->cache[size == m->cache[0].size ? 0 : 1];
    if (size != c->size)
        return NULL;
    struct slab *s = c->list[PARTIAL] ? c->list[PARTIAL] : c->list[EMPTY];
    if (!s) {
        long page = pages_for(m, 1, SLAB);
        if (page == NONE)
            return NULL;
        s = (struct slab *)(m->base + page * PAGE);
        *s = (struct slab){.cache = c};
        for (size_t i = c->per_slab; i-- > 0;) {
            void **slot = (void **)((char *)(s + 1) + i * size);
            *slot = s->free;
            s->free = slot;
        }
        enter(s);
    }
    leave(s);
    void **slot = s->free;
    s->free = *slot;
    s->used++;
    enter(s);
    return slot;
}

void object_free(struct memory *m, void *object)
{
    struct slab *s = (struct slab *)(m->base + page_of(m, object) * PAGE);
    leave(s);
    *(void **)object = s->free;
    s->free = object;
    s->used--;
    enter(s);
}

size_t memory_largest(const struct memory *m)
{
    for (unsigned order = m->top + 1; order-- > 0;)
        if (m->free[order] != NONE)
            return (size_t)1 << order;
    return 0;
}

void memory_delete(struct memory *m)
{
    if (!m)
        return;
    free(m->base);
    free(m);
}

static void ask(struct memory *m, size_t pages)
{
    void *p = page_alloc(m, pages);
    printf("%zu pages: %s, the largest free block has %zu\n", pages, p ? "granted" : "not there", memory_largest(m));
    if (p)
        page_free(m, p);
}

int main(void)
{
    struct memory *m = memory_new(8, 64, 256);
    if (!m)
        return 1;
    void *object = object_alloc(m, 64);
    ask(m, 3);
    ask(m, 8);
    object_free(m, object);
    ask(m, 8);
    memory_delete(m);
    return 0;
}
