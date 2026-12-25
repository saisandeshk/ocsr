#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

enum { MAX_SLOTS = 64, MAX_ROOTS = 64 };
enum tag { NIL, INTEGER, REFERENCE };

struct value {
    enum tag tag;
    int64_t integer;           /* only of an INTEGER */
    uint32_t slot, generation; /* only of a REFERENCE */
};

struct slot {
    struct value first, second;
    uint32_t generation;
    bool used, marked;
};

struct heap {
    size_t capacity; /* the slots from 0 to capacity - 1 are in use */
    struct slot slots[MAX_SLOTS];
};

struct collected {
    size_t live, reclaimed, free; /* slots */
};

struct runtime {
    struct heap heap;
    struct value roots[MAX_ROOTS]; /* the first depth ones protect pairs */
    size_t depth;
};

/* What to build: a number, or a pair of two parts. */
struct tree {
    const struct tree *left, *right; /* both NULL in a number */
    int64_t number;
};

/* From handles.c and reclaim.c. */
bool pair_new(struct heap *h, struct value first, struct value second, struct value *made);
bool collect(struct heap *h, const struct value *roots, size_t count, struct collected *result);

/* Builds the left part, then the right one, then the pair around them. *made is the result.
   False when the heap or the root stack is full. */
bool build(struct runtime *r, const struct tree *t, struct value *made)
{
    (void)r, (void)t, (void)made;
    return false;
}

int main(void)
{
    return 0;
}
