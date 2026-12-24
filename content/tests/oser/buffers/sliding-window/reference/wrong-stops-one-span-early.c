#include "reader.h"
#include <errno.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

bool span(const char *line, size_t length, size_t width, char delimiter, size_t *start, size_t *count)
{
    if (width == 0 || width > length)
        return false;
    size_t inside = 0;
    for (size_t i = 0; i < width; i++)
        inside += line[i] == delimiter;
    *start = 0;
    *count = inside;
    for (size_t end = width; end + 1 < length; end++) {
        inside += line[end] == delimiter;
        inside -= line[end - width] == delimiter;
        if (inside > *count) {
            *count = inside;
            *start = end - width + 1;
        }
    }
    return true;
}

/* A positive whole number and nothing else, or 0. */
static size_t positive(const char *text)
{
    char *end;
    if (text[0] < '0' || text[0] > '9')
        return 0;
    errno = 0;
    unsigned long long n = strtoull(text, &end, 10);
    return *end || errno ? 0 : (size_t)n;
}

int main(int argc, char **argv)
{
    size_t width = argc == 3 ? positive(argv[1]) : 0;
    if (!width || strlen(argv[2]) != 1) {
        fputs("usage: span <width, at least 1> <delimiter>\n", stderr);
        return 1;
    }
    struct reader *r = reader_new(stdin);
    const char *line;
    size_t length, start, count;
    int status = -1;
    while (r && (status = reader_next(r, &line, &length)) == 1)
        if (span(line, length, width, argv[2][0], &start, &count))
            printf("%zu %zu\n", start, count);
        else
            puts("-");
    reader_free(r);
    return status == 0 ? 0 : 1;
}
