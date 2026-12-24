/* Bytes, lines and fields. */
#ifndef LIBBYTES_H
#define LIBBYTES_H
#include <stdbool.h>
#include <stddef.h>
#include <stdio.h>

/* Bytes that belong to someone else. Good as long as their owner keeps them where they are. */
struct view {
    const char *start;
    size_t length;
};

/* A row of elements of one size that grows. */
struct array;
struct array *array_new(size_t size);
bool array_append(struct array *a, const void *element);
bool array_get(const struct array *a, size_t at, void *element);
const void *array_data(const struct array *a);
size_t array_length(const struct array *a);
void array_clear(struct array *a);
void array_free(struct array *a);

/* Line after line of a stream. A line is good until the next one is read. */
struct reader;
struct reader *reader_new(FILE *from);
int reader_next(struct reader *r, struct view *line);
void reader_free(struct reader *r);

/* The fields between the commas of a line, as views into it. */
bool split(struct view line, struct array *fields);
#endif
