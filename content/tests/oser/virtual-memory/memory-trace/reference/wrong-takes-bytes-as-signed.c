#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

bool sum_trace(const unsigned char *bytes, size_t size, const size_t *offsets, size_t n, uint64_t *sum)
{
    uint64_t total = 0;
    for (size_t i = 0; i < n; i++) {
        if (offsets[i] >= size) {
            return false;
        }
        total += (signed char)bytes[offsets[i]];
    }
    *sum = total;
    return true;
}

bool sum_trace_split(const unsigned char *bytes, size_t size, const size_t *offsets, size_t n, uint64_t *sum)
{
    uint64_t even = 0, odd = 0;
    size_t i = 0;
    for (; i + 1 < n; i += 2) {
        if (offsets[i] >= size || offsets[i + 1] >= size) {
            return false;
        }
        even += bytes[offsets[i]];
        odd += bytes[offsets[i + 1]];
    }
    if (i < n) {
        if (offsets[i] >= size) {
            return false;
        }
        even += bytes[offsets[i]];
    }
    *sum = even + odd;
    return true;
}

int main(void)
{
    static const unsigned char bytes[] = { 2, 5, 8 };
    size_t *offsets = NULL, n = 0, room = 0, offset;
    while (scanf("%zu", &offset) == 1) {
        if (n == room) {
            room = room ? 2 * room : 16;
            size_t *more = realloc(offsets, room * sizeof *more);
            if (more == NULL) {
                fputs("trace: no memory\n", stderr);
                free(offsets);
                return 1;
            }
            offsets = more;
        }
        offsets[n++] = offset;
    }
    uint64_t sum;
    bool ok = sum_trace(bytes, sizeof bytes, offsets, n, &sum);
    free(offsets);
    if (!ok) {
        fputs("trace: an offset is outside the array\n", stderr);
        return 1;
    }
    printf("%ju\n", (uintmax_t)sum);
    return 0;
}
