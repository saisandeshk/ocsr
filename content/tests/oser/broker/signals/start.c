#include <stdio.h>

int main(int argc, char **argv)
{
    if (argc != 2) {
        fprintf(stderr, "usage: worker FILE\n");
        return 1;
    }
    /* Read the interval from argv[1], and print a status after each of them. */
    printf("interval 0\n");
    return 0;
}
