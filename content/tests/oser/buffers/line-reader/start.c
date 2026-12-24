#include <stdio.h>
#include <stdlib.h>

struct reader {
    FILE *from;
};

struct reader *reader_new(FILE *from)
{
    (void)from;
    return NULL;
}

/* 1: a line, without its line break. 0: the end. -1: reading failed, or no memory. */
int reader_next(struct reader *r, const char **line, size_t *length)
{
    (void)r, (void)line, (void)length;
    return 0;
}

/* The stream stays open. */
void reader_free(struct reader *r)
{
    (void)r;
}

int main(void)
{
    /* Print every line of standard input with its number. */
    return 0;
}
