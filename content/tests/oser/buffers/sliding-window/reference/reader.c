#include "reader.h"
#include <stdbool.h>
#include <stdint.h>
#include <stdlib.h>

struct reader {
    FILE *from;
    char *data;
    size_t capacity;
};

struct reader *reader_new(FILE *from)
{
    struct reader *r = malloc(sizeof *r);
    if (r)
        *r = (struct reader){ .from = from };
    return r;
}

static bool grow(struct reader *r)
{
    if (r->capacity > SIZE_MAX / 2)
        return false;
    size_t capacity = r->capacity ? r->capacity * 2 : 64;
    char *data = realloc(r->data, capacity);
    if (!data)
        return false;
    r->data = data;
    r->capacity = capacity;
    return true;
}

int reader_next(struct reader *r, const char **line, size_t *length)
{
    size_t n = 0;
    int c, status = 1;
    for (;;) {
        if (n == r->capacity && !grow(r)) {
            status = -1;
            break;
        }
        c = getc(r->from);
        if (c == EOF) {
            status = ferror(r->from) ? -1 : n > 0;
            break;
        }
        if (c == '\n')
            break;
        r->data[n++] = (char)c;
    }
    *line = r->data;
    *length = n;
    return status;
}

void reader_free(struct reader *r)
{
    if (!r)
        return;
    free(r->data);
    free(r);
}
