#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>

/* What malloc returned is kept right before the aligned bytes. */
void *aligned_malloc(size_t size, size_t alignment)
{
    if (alignment < _Alignof(void *) || (alignment & (alignment - 1)) != 0) {
        return NULL;
    }
    /* In the worst case all but one byte of the alignment is skipped. */
    size_t extra = sizeof(void *) + (alignment - 1);
    if (size > SIZE_MAX - extra) {
        return NULL;
    }
    unsigned char *base = malloc(size + extra);
    if (base == NULL) {
        return NULL;
    }
    /* This takes an address to be a plain number, as it is on these systems. */
    uintptr_t first = (uintptr_t)(base + sizeof(void *));
    size_t padding = (alignment - first % alignment) % alignment;
    unsigned char *aligned = base + sizeof(void *) + padding;
    ((void **)aligned)[-1] = base;
    return aligned;
}

void aligned_free(void *ptr)
{
    free(((void **)ptr)[-1]);
}

int main(void)
{
    void *a = aligned_malloc(24, 64);
    void *b = aligned_malloc(100, 4096);
    int ok = a != NULL && b != NULL && (uintptr_t)a % 64 == 0 && (uintptr_t)b % 4096 == 0;
    if (a != NULL) aligned_free(a);
    if (b != NULL) aligned_free(b);
    return ok ? 0 : 1;
}
