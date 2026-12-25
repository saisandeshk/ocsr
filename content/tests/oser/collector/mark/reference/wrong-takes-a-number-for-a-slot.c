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

struct slot *pair_at(struct heap *h, struct value v);

/* Pairs that are marked, but whose children have not been looked at. Each pair gets in once at most. */
struct worklist {
    struct slot *slots[MAX_SLOTS];
    size_t count, found;
};

static bool discover(struct heap *h, struct worklist *w, struct value v)
{
    if (v.tag == NIL) {
        return true;
    }
    struct slot *s = v.tag == REFERENCE ? pair_at(h, v) : &h->slots[(size_t)v.integer % MAX_SLOTS];
    if (s == NULL) {
        return false;
    }
    if (!s->marked) {
        s->marked = true;
        w->found++;
        w->slots[w->count++] = s;
    }
    return true;
}

bool mark(struct heap *h, const struct value *roots, size_t count, size_t *found)
{
    struct worklist w = { .count = 0 };
    for (size_t i = 0; i < count; i++) {
        if (!discover(h, &w, roots[i])) {
            return false;
        }
    }
    while (w.count > 0) {
        struct slot *s = w.slots[--w.count];
        if (!discover(h, &w, s->first) || !discover(h, &w, s->second)) {
            return false;
        }
    }
    *found = w.found;
    return true;
}
