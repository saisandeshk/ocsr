#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>

struct connection {
    uint32_t id;
    uint64_t bytes;
};

/* A union has the size and the alignment that both need, and so does every slot of an array of them. */
union slot {
    struct {
        struct connection record;
        int in_use;
    };
};

struct pool {
    union slot *slots;
    size_t count;
};

struct pool *pool_new(size_t slots)
{
    if (slots > SIZE_MAX / sizeof(union slot)) {
        return NULL;
    }
    struct pool *p = malloc(sizeof *p);
    union slot *all = malloc(slots * sizeof *all);
    if (p == NULL || all == NULL) {
        free(p);
        free(all);
        return NULL;
    }
    *p = (struct pool){ all, slots };
    for (size_t i = 0; i < slots; i++) {
        all[i].in_use = 0;
    }
    return p;
}

struct connection *pool_take(struct pool *p)
{
    for (size_t i = 0; i < p->count; i++) {
        if (!p->slots[i].in_use) {
            p->slots[i].in_use = 1;
            return &p->slots[i].record;
        }
    }
    return NULL;
}

void pool_give(struct pool *p, struct connection *c)
{
    union slot *s = (union slot *)c;
    (void)p;
    s->in_use = 0;
}

void pool_free(struct pool *p)
{
    free(p->slots);
    free(p);
}

int main(void)
{
    struct pool *p = pool_new(2);
    if (p == NULL) {
        return 1;
    }
    struct connection *a = pool_take(p), *b = pool_take(p);
    int ok = a != NULL && b != NULL && pool_take(p) == NULL;
    pool_free(p);
    return ok ? 0 : 1;
}
