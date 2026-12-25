#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

enum { MAX_SLOTS = 64, MAX_ROOTS = 64 };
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

struct runtime {
    struct heap heap;
    struct value roots[MAX_ROOTS];
    size_t depth;
};

struct tree {
    const struct tree *left, *right;
    int64_t number;
};

void heap_init(struct heap *h, size_t capacity);
bool pair_new(struct heap *h, struct value first, struct value second, struct value *made);
bool collect(struct heap *h, const struct value *roots, size_t count, struct collected *result);

static bool protect(struct runtime *r, struct value v)
{
    if (r->depth == MAX_ROOTS) {
        return false;
    }
    r->roots[r->depth++] = v;
    return true;
}

bool build(struct runtime *r, const struct tree *t, struct value *made)
{
    if (t->left == NULL) {
        *made = (struct value){ .tag = INTEGER, .integer = t->number };
        return true;
    }
    size_t before = r->depth;
    struct value left, right;
    struct collected c;
    /* Each child is a root before the next collection. That can be inside the other child. */
    bool ok = build(r, t->left, &left) && protect(r, left) && build(r, t->right, &right) && protect(r, right) &&
              (pair_new(&r->heap, left, right, made) ||
               (collect(&r->heap, r->roots, r->depth, &c) && pair_new(&r->heap, left, right, made)));
    r->depth = before;
    return ok;
}

int main(void)
{
    static struct runtime r;
    heap_init(&r.heap, 3);
    struct tree n = { .number = 1 }, pair = { .left = &n, .right = &n }, both = { .left = &pair, .right = &pair };
    struct value made;
    return build(&r, &both, &made) && r.depth == 0 ? 0 : 1;
}
