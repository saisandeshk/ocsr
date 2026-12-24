#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

struct bytes {
    unsigned char *data;
    size_t length, capacity;
};

struct bytes *bytes_new(void)
{
    struct bytes *b = malloc(sizeof *b);
    if (!b)
        return NULL;
    b->length = 0;
    b->capacity = 4;
    b->data = malloc(b->capacity);
    if (!b->data) {
        free(b);
        return NULL;
    }
    return b;
}

static bool grow(struct bytes *b)
{
    if (b->capacity > SIZE_MAX / 2)
        return false;
    unsigned char *data = realloc(b->data, b->capacity * 2);
    if (!data)
        return false;
    b->data = data;
    b->capacity *= 2;
    return true;
}

bool bytes_append(struct bytes *b, unsigned char byte)
{
    if (b->length == b->capacity && !grow(b))
        return false;
    b->data[b->length++] = byte;
    return true;
}

bool bytes_get(const struct bytes *b, size_t at, unsigned char *byte)
{
    if (at >= b->capacity)
        return false;
    *byte = b->data[at];
    return true;
}

size_t bytes_length(const struct bytes *b)
{
    return b->length;
}

size_t bytes_capacity(const struct bytes *b)
{
    return b->capacity;
}

void bytes_free(struct bytes *b)
{
    if (!b)
        return;
    free(b->data);
    free(b);
}

int main(void)
{
    struct bytes *b = bytes_new();
    int c;
    if (!b)
        return 1;
    while ((c = getchar()) != EOF)
        if (!bytes_append(b, (unsigned char)c)) {
            fputs("reverse: out of memory\n", stderr);
            bytes_free(b);
            return 1;
        }
    for (size_t at = bytes_length(b); at > 0; at--) {
        unsigned char byte = 0;
        bytes_get(b, at - 1, &byte);
        putchar(byte);
    }
    bytes_free(b);
    return 0;
}
