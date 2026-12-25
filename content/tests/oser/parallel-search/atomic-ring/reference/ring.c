#include "ring.h"
#include <stdatomic.h>
#include <stdlib.h>

struct ring {
    size_t slots;
    /* The next slot to read, changed only by the reader, and the next to write, changed only by the writer. */
    _Alignas(64) atomic_size_t head;
    _Alignas(64) atomic_size_t tail;
    int value[];
};

struct ring *ring_new(size_t slots)
{
    size_t size = sizeof(struct ring) + slots * sizeof(int);
    struct ring *r = aligned_alloc(64, (size + 63) / 64 * 64);
    if (!r)
        return NULL;
    r->slots = slots;
    atomic_init(&r->head, 0);
    atomic_init(&r->tail, 0);
    return r;
}

bool ring_push(struct ring *r, int value)
{
    size_t tail = atomic_load_explicit(&r->tail, memory_order_relaxed); /* our own */
    size_t next = (tail + 1) % r->slots;
    /* Acquire: the reader has finished with the slots that it has passed. */
    if (next == atomic_load_explicit(&r->head, memory_order_acquire))
        return false;
    r->value[tail] = value;
    /* Release: who sees the new tail sees the value too. */
    atomic_store_explicit(&r->tail, next, memory_order_release);
    return true;
}

bool ring_pop(struct ring *r, int *value)
{
    size_t head = atomic_load_explicit(&r->head, memory_order_relaxed);
    if (head == atomic_load_explicit(&r->tail, memory_order_acquire))
        return false;
    *value = r->value[head];
    atomic_store_explicit(&r->head, (head + 1) % r->slots, memory_order_release);
    return true;
}

void ring_free(struct ring *r)
{
    free(r);
}
