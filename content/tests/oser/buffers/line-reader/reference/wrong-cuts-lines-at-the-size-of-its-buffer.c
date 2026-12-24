#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

struct reader {
    FILE *from;
    char *data;
    size_t capacity;
};

struct reader *reader_new(FILE *from)
{
    struct reader *r = malloc(sizeof *r);
    if (!r)
        return NULL;
    r->from = from;
    r->data = NULL;
    r->capacity = 0;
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
    while (r->capacity < 512)
        if (!grow(r))
            return -1;
    if (!fgets(r->data, (int)r->capacity, r->from))
        return ferror(r->from) ? -1 : 0;
    *line = r->data;
    *length = strcspn(r->data, "\n");
    return 1;
}

void reader_free(struct reader *r)
{
    if (!r)
        return;
    free(r->data);
    free(r);
}

int main(void)
{
    struct reader *r = reader_new(stdin);
    const char *line;
    size_t length;
    int status = -1;
    if (r)
        for (size_t number = 1; (status = reader_next(r, &line, &length)) == 1; number++) {
            printf("%zu ", number);
            fwrite(line, 1, length, stdout);
            putchar('\n');
        }
    reader_free(r);
    if (status == -1) {
        fputs("number: cannot read the next line\n", stderr);
        return 1;
    }
    return 0;
}
