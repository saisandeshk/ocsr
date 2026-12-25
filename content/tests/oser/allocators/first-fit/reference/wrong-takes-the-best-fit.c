#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>

/* The region is a row of blocks without gaps. Each begins with this, and its size counts it too.
   Sizes and offsets are multiples of UNIT, which is also the size of this struct. */
struct block {
    size_t size;
    size_t next; /* the offset of the next hole, or one of these two */
};
#define END SIZE_MAX
#define IN_USE (SIZE_MAX - 1)

enum { UNIT = 16 };
_Static_assert(sizeof(struct block) == UNIT, "a payload begins at a multiple of 16");

struct freelist {
    unsigned char *bytes;
    size_t size;
    size_t first; /* holes are linked in the order of their offsets */
};

static struct block *at(const struct freelist *f, size_t offset)
{
    return (struct block *)(f->bytes + offset);
}

struct freelist *freelist_new(size_t bytes)
{
    size_t size = bytes / UNIT * UNIT;
    if (size < 2 * UNIT) {
        return NULL;
    }
    struct freelist *f = malloc(sizeof *f);
    unsigned char *all = malloc(size);
    if (f == NULL || all == NULL) {
        free(f);
        free(all);
        return NULL;
    }
    *f = (struct freelist){ all, size, 0 };
    *at(f, 0) = (struct block){ size, END };
    return f;
}

void *freelist_alloc(struct freelist *f, size_t size)
{
    if (size > f->size) {
        return NULL; /* and the sum below cannot wrap around */
    }
    size_t need = (sizeof(struct block) + size + UNIT - 1) / UNIT * UNIT;
    size_t *link = NULL;
    for (size_t *l = &f->first; *l != END; l = &at(f, *l)->next) {
        if (at(f, *l)->size >= need && (link == NULL || at(f, *l)->size < at(f, *link)->size)) {
            link = l;
        }
    }
    if (link == NULL) {
        return NULL;
    }
    struct block *b = at(f, *link);
    size_t rest = b->size - need;
    if (rest >= 2 * UNIT) {
        *at(f, *link + need) = (struct block){ rest, b->next };
        b->size = need;
        *link += need;
    } else {
        *link = b->next; /* what is left could hold nothing: it goes along */
    }
    b->next = IN_USE;
    return b + 1;
}

void freelist_release(struct freelist *f, void *block)
{
    struct block *b = (struct block *)block - 1;
    size_t offset = (size_t)((unsigned char *)b - f->bytes);
    size_t before = END, after = f->first;
    while (after != END && after < offset) {
        before = after;
        after = at(f, after)->next;
    }
    b->next = after;
    if (after != END && offset + b->size == after) {
        b->size += at(f, after)->size;
        b->next = at(f, after)->next;
    }
    if (before == END) {
        f->first = offset;
    } else if (before + at(f, before)->size == offset) {
        at(f, before)->size += b->size;
        at(f, before)->next = b->next;
    } else {
        at(f, before)->next = offset;
    }
}

size_t freelist_holes(const struct freelist *f, size_t *sizes, size_t max)
{
    size_t n = 0;
    for (size_t hole = f->first; hole != END; hole = at(f, hole)->next) {
        if (n < max) {
            sizes[n] = at(f, hole)->size - sizeof(struct block);
        }
        n++;
    }
    return n;
}

void freelist_free(struct freelist *f)
{
    free(f->bytes);
    free(f);
}
