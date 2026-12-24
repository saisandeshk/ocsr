/* The library. The declarations belong in libbytes.h, which pick.c and grep.c include as well. */
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>

struct view {
    const char *start;
    size_t length;
};

struct array {
    int todo;
};

struct array *array_new(size_t size)
{
    (void)size;
    return NULL;
}

/* Copies the element in. False when there is no memory: then nothing has changed. */
bool array_append(struct array *a, const void *element)
{
    (void)a, (void)element;
    return false;
}

/* Copies the element out. False when nothing is there. */
bool array_get(const struct array *a, size_t at, void *element)
{
    (void)a, (void)at, (void)element;
    return false;
}

/* All elements in a row, good until the next append. */
const void *array_data(const struct array *a)
{
    (void)a;
    return NULL;
}

size_t array_length(const struct array *a)
{
    (void)a;
    return 0;
}

/* Length 0. The memory is kept. */
void array_clear(struct array *a)
{
    (void)a;
}

void array_free(struct array *a)
{
    (void)a;
}

struct reader {
    int todo;
};

struct reader *reader_new(FILE *from)
{
    (void)from;
    return NULL;
}

/* 1: a line, without its line break. 0: the end. -1: a failure. */
int reader_next(struct reader *r, struct view *line)
{
    (void)r, (void)line;
    return 0;
}

void reader_free(struct reader *r)
{
    (void)r;
}

/* Clears the array, then adds a view for each field. */
bool split(struct view line, struct array *fields)
{
    (void)line, (void)fields;
    return false;
}
