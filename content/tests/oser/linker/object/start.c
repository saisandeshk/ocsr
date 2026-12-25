#include <stdio.h>

int main(int argc, char **argv)
{
    FILE *in = argc == 2 ? fopen(argv[1], "r") : NULL;
    if (!in) {
        fprintf(stderr, "no file to read\n");
        return 1;
    }
    char line[256];
    for (unsigned number = 1; fgets(line, sizeof line, in); number++) {
        /* one instruction or one label */
    }
    printf("\n");
    return 0;
}
