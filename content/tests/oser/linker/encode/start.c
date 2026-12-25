#include <stdio.h>

int main(int argc, char **argv)
{
    FILE *in = argc == 2 ? fopen(argv[1], "r") : stdin;
    if (!in) {
        perror(argv[1]);
        return 1;
    }
    char line[256];
    for (unsigned number = 1; fgets(line, sizeof line, in); number++) {
        /* one instruction */
    }
    printf("error\n");
    return 0;
}
