#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

enum { BITS = 64 };

struct store {
    size_t slots;
    size_t from; /* no word before this one has a free slot */
    uint64_t *taken; /* one bit per slot, 1 when it holds a record */
    int *records;
};

static size_t words(size_t slots)
{
    return slots / BITS + (slots % BITS != 0);
}

struct store *store_new(size_t slots)
{
    struct store *s = malloc(sizeof *s);
    if (!s)
        return NULL;
    s->slots = slots;
    s->from = 0;
    s->taken = calloc(words(slots), sizeof *s->taken);
    s->records = calloc(slots, sizeof *s->records);
    if (!s->taken || !s->records) {
        free(s->taken);
        free(s->records);
        free(s);
        return NULL;
    }
    /* The bits behind the last slot count as taken, so that nobody gets them. */
    if (slots % BITS)
        s->taken[words(slots) - 1] = ~UINT64_C(0) << slots % BITS;
    return s;
}

long store_add(struct store *s, int record)
{
    for (size_t w = s->from; w < words(s->slots); w++) {
        uint64_t open = ~s->taken[w];
        if (!open)
            continue;
        unsigned bit = 0;
        while (!(open >> bit & 1))
            bit++;
        s->from = w;
        s->taken[w] |= UINT64_C(1) << bit;
        s->records[w * BITS + bit] = record;
        return (long)(w * BITS + bit);
    }
    s->from = words(s->slots);
    return -1;
}

static bool holds(const struct store *s, long handle)
{
    return handle >= 0 && (size_t)handle < s->slots && s->taken[handle / BITS] >> handle % BITS & 1;
}

bool store_get(const struct store *s, long handle, int *record)
{
    if (!holds(s, handle))
        return false;
    *record = s->records[handle];
    return true;
}

bool store_remove(struct store *s, long handle)
{
    if (handle < 0 || (size_t)handle >= s->slots)
        return false;
    size_t w = (size_t)handle / BITS;
    s->taken[w] ^= UINT64_C(1) << handle % BITS;
    if (w < s->from)
        s->from = w;
    return true;
}

void store_free(struct store *s)
{
    if (!s)
        return;
    free(s->taken);
    free(s->records);
    free(s);
}

int main(void)
{
    struct store *s = store_new(2);
    if (!s)
        return 1;
    long a = store_add(s, 'A'), b = store_add(s, 'B');
    printf("A is in slot %ld, B in slot %ld\n", a, b);
    store_remove(s, a);
    printf("C is in slot %ld\n", store_add(s, 'C'));
    store_free(s);
    return 0;
}
