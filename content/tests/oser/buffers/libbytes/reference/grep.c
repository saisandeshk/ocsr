#define _GNU_SOURCE
#include "libbytes.h"
#include <string.h>

int main(int argc, char **argv)
{
    if (argc != 2) {
        fputs("usage: grep <text>\n", stderr);
        return 1;
    }
    struct reader *r = reader_new(stdin);
    struct view line;
    int status = -1;
    while (r && (status = reader_next(r, &line)) == 1)
        if (memmem(line.start, line.length, argv[1], strlen(argv[1]))) {
            fwrite(line.start, 1, line.length, stdout);
            putchar('\n');
        }
    reader_free(r);
    return status == 0 ? 0 : 1;
}
