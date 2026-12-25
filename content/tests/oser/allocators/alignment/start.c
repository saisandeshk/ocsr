#include <stddef.h>
#include <stdlib.h>

/* size bytes that begin at a multiple of alignment. NULL when that cannot be done. */
void *aligned_malloc(size_t size, size_t alignment)
{
    (void)size, (void)alignment;
    return NULL;
}

/* Releases what aligned_malloc returned. */
void aligned_free(void *ptr)
{
    (void)ptr;
}

int main(void)
{
    return 0;
}
