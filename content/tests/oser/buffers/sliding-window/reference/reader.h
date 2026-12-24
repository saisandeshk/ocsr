/* The line reader of step 2. */
#ifndef READER_H
#define READER_H
#include <stdio.h>

struct reader;
struct reader *reader_new(FILE *from);
int reader_next(struct reader *r, const char **line, size_t *length);
void reader_free(struct reader *r);
#endif
