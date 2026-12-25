#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

enum { MAX_SLOTS = 64 };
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

/* From handles.c. */
struct slot *pair_at(struct heap *h, struct value v);

/* Sets the mark of each pair that can be reached from the roots, and of no other. *found is how
   many pairs that are. False when it comes to a reference that is not valid. */
bool mark(struct heap *h, const struct value *roots, size_t count, size_t *found)
{
    (void)h, (void)roots, (void)count, (void)found;
    return false;
}
