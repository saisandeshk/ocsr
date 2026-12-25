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

struct collected {
    size_t live, reclaimed, free; /* slots */
};

/* From mark.c. */
bool mark(struct heap *h, const struct value *roots, size_t count, size_t *found);

/* Frees every pair that cannot be reached from the roots. False when it comes to a reference
   that is not valid: then nothing is freed. */
bool collect(struct heap *h, const struct value *roots, size_t count, struct collected *result)
{
    (void)h, (void)roots, (void)count, (void)result;
    return false;
}
