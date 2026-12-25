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
    uint32_t generation;
    bool used, marked;
};

struct heap {
    size_t capacity;
    struct slot slots[MAX_SLOTS];
};

struct collected {
    size_t live, reclaimed, free;
};

bool mark(struct heap *h, const struct value *roots, size_t count, size_t *found);

bool collect(struct heap *h, const struct value *roots, size_t count, struct collected *result)
{
    size_t found;
    bool ok = mark(h, roots, count, &found);
    if (!ok) {
        return false;
    }
    struct collected c = { 0 };
    for (size_t i = 0; i < h->capacity; i++) {
        struct slot *s = &h->slots[i];
        if (ok && s->used && !s->marked) {
            s->used = false; /* the next pair in this slot gets a new generation */
            c.reclaimed++;
        }
        s->marked = false;
        c.live += s->used;
        c.free += !s->used;
    }
    *result = c;
    return ok;
}
