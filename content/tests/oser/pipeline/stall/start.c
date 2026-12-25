#include <stdint.h>
#include <stdio.h>

int main(void)
{
    uint16_t program[256];
    unsigned count = 0;
    for (unsigned word; count < 256 && scanf("%4x", &word) == 1;)
        program[count++] = (uint16_t)word;

    /* Your program of the step before goes on here. */
    unsigned retired = 0, cycle = 0;
    (void)program;
    printf("halt: %u instructions, %u cycles\n", retired, cycle);
}
