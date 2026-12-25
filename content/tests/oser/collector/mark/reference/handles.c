#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

enum { MAX_SLOTS = 64 };
enum tag { NIL, INTEGER, REFERENCE };

struct value {
    enum tag tag;
    int64_t integer;
    uint32_t slot, generation;
};

struct slot {
    struct value first, second;
    uint32_t generation; /* goes up with each new pair in this slot */
    bool used, marked;
};

struct heap {
    size_t capacity;
    struct slot slots[MAX_SLOTS];
};

void heap_init(struct heap *h, size_t capacity)
{
    *h = (struct heap){ .capacity = capacity };
}

bool pair_new(struct heap *h, struct value first, struct value second, struct value *made)
{
    for (uint32_t i = 0; i < h->capacity; i++) {
        struct slot *s = &h->slots[i];
        /* A slot whose generations are used up is never free again: an old reference could seem valid. */
        if (!s->used && s->generation < UINT32_MAX) {
            *s = (struct slot){ .first = first, .second = second, .generation = s->generation + 1, .used = true };
            *made = (struct value){ .tag = REFERENCE, .slot = i, .generation = s->generation };
            return true;
        }
    }
    return false;
}

struct slot *pair_at(struct heap *h, struct value v)
{
    if (v.tag != REFERENCE || v.slot >= h->capacity) {
        return NULL;
    }
    struct slot *s = &h->slots[v.slot];
    return s->used && s->generation == v.generation ? s : NULL;
}

bool pair_release(struct heap *h, struct value v)
{
    struct slot *s = pair_at(h, v);
    if (s == NULL) {
        return false;
    }
    s->used = false;
    return true;
}
