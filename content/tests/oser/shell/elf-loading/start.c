#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int main(int argc, char **argv)
{
    if (argc < 2) {
        fprintf(stderr, "usage: mapview pid [address]...\n");
        return 2;
    }
    char path[64];
    snprintf(path, sizeof path, "/proc/%s/maps", argv[1]);
    /* Read this file line by line. Without addresses, print the executable mappings of files.
       With addresses, find the mapping of each. */
    return 0;
}
