All steps of this project share these definitions, so take them as they are:

```c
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
```

The tests call these functions:

```c
/* An empty heap, whatever was in its memory before. */
void heap_init(struct heap *h, size_t capacity);

/* Puts a new pair into the lowest free slot. *made refers to it.
   False when no slot is free. */
bool pair_new(struct heap *h, struct value first, struct value second,
              struct value *made);

/* The slot of the pair that v refers to. NULL when v is no reference or
   not a valid one. */
struct slot *pair_at(struct heap *h, struct value v);

/* Frees the slot. False when v is no reference or not a valid one. */
bool pair_release(struct heap *h, struct value v);
```

Which generation comes first, and what happens before the counter wraps, is not tested. Later steps use this file too, so keep `main` in another one.
