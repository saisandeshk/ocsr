#include "libbytes.h"
#include <errno.h>
#include <stdlib.h>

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
    size_t number = argc == 2 ? positive(argv[1]) : 0;
    if (!number) {
        fputs("usage: pick <number of the field, from 1>\n", stderr);
        return 1;
    }
    struct reader *r = reader_new(stdin);
    struct array *fields = array_new(sizeof(struct view));
    struct view line, field;
    int status = -1;
    if (r && fields)
        while ((status = reader_next(r, &line)) == 1) {
            if (!split(line, fields)) {
                status = -1;
                break;
            }
            if (array_get(fields, number - 1, &field))
                fwrite(field.start, 1, field.length, stdout);
            putchar('\n');
        }
    array_free(fields);
    reader_free(r);
    return status == 0 ? 0 : 1;
}
