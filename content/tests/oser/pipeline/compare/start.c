#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int main(int argc, char **argv)
{
    /* ./compare, or ./compare report LIMIT, or ./compare without-forwarding LIMIT */
    int report = argc == 3 && strcmp(argv[1], "report") == 0;
    unsigned long limit = argc == 3 ? strtoul(argv[2], NULL, 10) : 1000000;
    (void)limit;

    uint16_t program[256];
    unsigned count = 0;
    for (unsigned word; count < 256 && scanf("%4x", &word) == 1;)
        program[count++] = (uint16_t)word;
    (void)program;

    if (report)
        printf("limit\nretired 0\ncycles 0\nstalls 0\ndiscarded 0\n");
    else
        printf("0 0\n");
}
