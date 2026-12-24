#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>

struct bytes {
    int todo;
};

/* Empty. NULL when there is no memory for it. */
struct bytes *bytes_new(void)
{
    return NULL;
}

/* False when there is no memory to grow: then nothing has changed. */
bool bytes_append(struct bytes *b, unsigned char byte)
{
    (void)b, (void)byte;
    return false;
}

/* False when nothing is stored at this position. */
bool bytes_get(const struct bytes *b, size_t at, unsigned char *byte)
{
    (void)b, (void)at, (void)byte;
    return false;
}

size_t bytes_length(const struct bytes *b)
{
    (void)b;
    return 0;
}

size_t bytes_capacity(const struct bytes *b)
{
    (void)b;
    return 0;
}

void bytes_free(struct bytes *b)
{
    (void)b;
}

int main(void)
{
    /* Read every byte, then print them in reverse order. */
    return 0;
}
