#include <stdbool.h>
#include <stdio.h>

/* Copy the file `from` to the new file `to`. True if every byte is there. */
bool copy_buffered(const char *from, const char *to)
{
    (void)from, (void)to;
    return false;
}

/* The same, but the bytes of `from` come from a mapping. */
bool copy_mapped(const char *from, const char *to)
{
    (void)from, (void)to;
    return false;
}

int main(int argc, char **argv)
{
    if (argc != 4) {
        fprintf(stderr, "usage: file-copy FROM BUFFERED-COPY MAPPED-COPY\n");
        return 1;
    }
    /* Copy argv[1] both ways and compare the copies with it. */
    return copy_buffered(argv[1], argv[2]) && copy_mapped(argv[1], argv[3]) ? 0 : 1;
}
