#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>

struct connection {
    uint32_t id;
    uint64_t bytes;
};

/* A union has the size and the alignment that both need, and so does every slot of an array of them. */
union slot {
    struct connection record;
    union slot *next;
};

struct pool {
    union slot *slots, *unused;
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
    *p = (struct pool){ all, NULL };
    for (size_t i = slots; i > 0; i--) {
        all[i - 1].next = p->unused;
        p->unused = &all[i - 1];
    }
    return p;
}

struct connection *pool_take(struct pool *p)
{
    union slot *s = p->unused;
    if (s == NULL) {
        return NULL;
    }
    p->unused = s->next;
    s->record = (struct connection){ 0 };
    return &s->record;
}

void pool_give(struct pool *p, struct connection *c)
{
    union slot *s = (union slot *)c;
    s->next = p->unused;
    p->unused = s;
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
