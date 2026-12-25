#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>

struct range {
    uint64_t start, end; /* the end is not a part of it */
};

struct regions {
    int todo;
};

/* Nothing is mapped yet. NULL without memory. */
struct regions *regions_new(void)
{
    return NULL;
}

/* False for a range that is empty, not made of whole pages, or overlaps one that is mapped,
   and without memory. */
bool regions_map(struct regions *r, uint64_t start, uint64_t end)
{
    (void)r, (void)start, (void)end;
    return false;
}

/* Nothing between start and end is mapped afterwards, whatever was. */
bool regions_unmap(struct regions *r, uint64_t start, uint64_t end)
{
    (void)r, (void)start, (void)end;
    return false;
}

/* The range this address is in. False when it is not mapped. */
bool regions_lookup(const struct regions *r, uint64_t address, struct range *found)
{
    (void)r, (void)address, (void)found;
    return false;
}

/* The same with recursion. *depth is how many calls were open at once, the first one included. */
bool regions_lookup_recursive(const struct regions *r, uint64_t address, struct range *found,
                              size_t *depth)
{
    (void)r, (void)address, (void)found, (void)depth;
    return false;
}

/* How many ranges there are. Writes the first max of them, in order. */
size_t regions_dump(const struct regions *r, struct range *to, size_t max)
{
    (void)r, (void)to, (void)max;
    return 0;
}

void regions_free(struct regions *r)
{
    (void)r;
}

int main(void)
{
    return 0;
}
