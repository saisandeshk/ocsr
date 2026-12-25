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

/* An empty heap, whatever was in its memory before. */
void heap_init(struct heap *h, size_t capacity)
{
    (void)h, (void)capacity;
}

/* Puts a new pair into the lowest free slot. *made refers to it. False when no slot is free. */
bool pair_new(struct heap *h, struct value first, struct value second, struct value *made)
{
    (void)h, (void)first, (void)second, (void)made;
    return false;
}

/* The slot of the pair that v refers to. NULL when v is no reference or not a valid one. */
struct slot *pair_at(struct heap *h, struct value v)
{
    (void)h, (void)v;
    return NULL;
}

/* Frees the slot. False when v is no reference or not a valid one. */
bool pair_release(struct heap *h, struct value v)
{
    (void)h, (void)v;
    return false;
}
