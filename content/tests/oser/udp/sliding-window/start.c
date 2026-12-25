#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>

int main(int argc, char **argv)
{
    if (argc != 3) {
        fprintf(stderr, "usage: window width messages\n");
        return 2;
    }
    long width = atol(argv[1]), messages = atol(argv[2]);
    (void)width, (void)messages;
    char event[16];
    long number;
    while (scanf("%15s %ld", event, &number) == 2) {
    }
    return 0;
}
