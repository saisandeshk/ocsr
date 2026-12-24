#include "libbytes.h"
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

struct array {
    unsigned char *data;
    size_t size, length, capacity;
};

struct array *array_new(size_t size)
{
    struct array *a = malloc(sizeof *a);
    if (a)
        *a = (struct array){ .size = size };
    return a;
}

static bool grow(struct array *a)
{
    size_t capacity = a->capacity ? a->capacity * 2 : 8;
    if (a->capacity > SIZE_MAX / 2 || capacity > SIZE_MAX / a->size)
        return false;
    unsigned char *data = realloc(a->data, capacity * a->size);
    if (!data)
        return false;
    a->data = data;
    a->capacity = capacity;
    return true;
}

bool array_append(struct array *a, const void *element)
{
    if (a->length == a->capacity && !grow(a))
        return false;
    memcpy(a->data + a->length * a->size, element, a->size);
    a->length++;
    return true;
}

bool array_get(const struct array *a, size_t at, void *element)
{
    if (at >= a->length)
        return false;
    memcpy(element, a->data + at * a->size, a->size);
    return true;
}

const void *array_data(const struct array *a)
{
    return a->data;
}

size_t array_length(const struct array *a)
{
    return a->length;
}

void array_clear(struct array *a)
{
    free(a->data);
    a->data = NULL;
    a->length = a->capacity = 0;
}

void array_free(struct array *a)
{
    if (!a)
        return;
    free(a->data);
    free(a);
}

struct reader {
    FILE *from;
    struct array *bytes;
};

struct reader *reader_new(FILE *from)
{
    struct reader *r = malloc(sizeof *r);
    if (!r)
        return NULL;
    r->from = from;
    r->bytes = array_new(1);
    if (!r->bytes) {
        free(r);
        return NULL;
    }
    return r;
}

int reader_next(struct reader *r, struct view *line)
{
    int c;
    bool fits = true;
    array_clear(r->bytes);
    while (fits && (c = getc(r->from)) != EOF && c != '\n')
        fits = array_append(r->bytes, &(char){ (char)c });
    *line = (struct view){ array_data(r->bytes), array_length(r->bytes) };
    if (!line->start)
        line->start = "";
    if (!fits || (c == EOF && ferror(r->from)))
        return -1;
    return c == '\n' || line->length > 0;
}

void reader_free(struct reader *r)
{
    if (!r)
        return;
    array_free(r->bytes);
    free(r);
}

bool split(struct view line, struct array *fields)
{
    const char *at = line.start, *end = at + line.length;
    array_clear(fields);
    for (;;) {
        const char *comma = memchr(at, ',', (size_t)(end - at));
        struct view field = { at, (size_t)((comma ? comma : end) - at) };
        if (!array_append(fields, &field))
            return false;
        if (!comma)
            return true;
        at = comma + 1;
    }
}
