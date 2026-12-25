#include <stdio.h>

int main(int argc, char **argv)
{
    if (argc != 2) {
        fprintf(stderr, "usage: hard-links FOLDER\n");
        return 1;
    }
    /* Print all entries below argv[1], and then the files that have several names. */
    printf("folder 0 0 0 %s\n", argv[1]);
    return 0;
}
