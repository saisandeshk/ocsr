#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

struct range {
    uint64_t start, end;
};

/* Sorted, and no two overlap: the starts and the ends are both in ascending order. */
struct regions {
    struct range *ranges;
    size_t count, room;
};

struct regions *regions_new(void)
{
    return calloc(1, sizeof(struct regions));
}

void regions_free(struct regions *r)
{
    free(r->ranges);
    free(r);
}

static bool is_valid(uint64_t start, uint64_t end)
{
    return start < end && start % 4096 == 0 && end % 4096 == 0;
}

/* How many ranges start at or before this address. The last of them is the only one it can be in. */
static size_t started(const struct regions *r, uint64_t address)
{
    size_t low = 0, high = r->count;
    while (low < high) {
        size_t middle = low + (high - low) / 2;
        if (r->ranges[middle].start <= address) {
            low = middle + 1;
        } else {
            high = middle;
        }
    }
    return low;
}

static size_t started_recursive(const struct regions *r, uint64_t address, size_t low, size_t high, size_t *depth)
{
    ++*depth;
    if (low == high) {
        return low;
    }
    size_t middle = low + (high - low) / 2;
    return r->ranges[middle].start <= address ? started_recursive(r, address, middle + 1, high, depth)
                                              : started_recursive(r, address, low, middle, depth);
}

static bool is_in(const struct regions *r, size_t started, uint64_t address, struct range *found)
{
    if (started == 0 || address < r->ranges[started - 1].start) {
        return false;
    }
    *found = r->ranges[started - 1];
    return true;
}

bool regions_lookup(const struct regions *r, uint64_t address, struct range *found)
{
    return is_in(r, started(r, address), address, found);
}

bool regions_lookup_recursive(const struct regions *r, uint64_t address, struct range *found, size_t *depth)
{
    *depth = 0;
    return is_in(r, started_recursive(r, address, 0, r->count, depth), address, found);
}

static bool insert(struct regions *r, size_t at, struct range range)
{
    if (r->count == r->room) {
        size_t room = r->room ? 2 * r->room : 8;
        struct range *more = realloc(r->ranges, room * sizeof *more);
        if (more == NULL) {
            return false;
        }
        r->ranges = more;
        r->room = room;
    }
    memmove(&r->ranges[at + 1], &r->ranges[at], (r->count - at) * sizeof *r->ranges);
    r->ranges[at] = range;
    r->count++;
    return true;
}

bool regions_map(struct regions *r, uint64_t start, uint64_t end)
{
    if (!is_valid(start, end)) {
        return false;
    }
    size_t at = started(r, start);
    if ((at > 0 && r->ranges[at - 1].end > start) || (at < r->count && r->ranges[at].start < end)) {
        return false;
    }
    return insert(r, at, (struct range){ start, end });
}

bool regions_unmap(struct regions *r, uint64_t start, uint64_t end)
{
    if (!is_valid(start, end)) {
        return false;
    }
    /* from: the first range that ends after start. to: the first that begins at end or later. */
    size_t from = started(r, start), to = started(r, end - 1);
    if (from > 0 && r->ranges[from - 1].end > start) {
        from--;
    }
    if (from == to) {
        return true;
    }
    struct range first = r->ranges[from], last = r->ranges[to - 1];
    if (first.start < start && end < last.end && to - from == 1) {
        if (!insert(r, to, (struct range){ end, last.end })) {
            return false;
        }
        r->ranges[from].end = start;
        return true;
    }
    if (first.start < start) {
        r->ranges[from++].end = start;
    }
    if (end < last.end) {
        r->ranges[--to].start = end;
    }
    memmove(&r->ranges[from], &r->ranges[to], (r->count - to) * sizeof *r->ranges);
    r->count -= to - from;
    return true;
}

size_t regions_dump(const struct regions *r, struct range *to, size_t max)
{
    for (size_t i = 0; i < r->count && i < max; i++) {
        to[i] = r->ranges[i];
    }
    return r->count;
}

int main(void)
{
    struct regions *r = regions_new();
    struct range found;
    bool ok = r != NULL && regions_map(r, 0x1000, 0x4000) && regions_unmap(r, 0x2000, 0x3000) &&
              !regions_lookup(r, 0x2000, &found) && regions_lookup(r, 0x3000, &found);
    if (r != NULL) {
        regions_free(r);
    }
    return ok ? 0 : 1;
}
