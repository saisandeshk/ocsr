#include <stdbool.h>
#include <stdint.h>

/* One column: its sum bit and the carry for the next column. */
void full_add(bool a, bool b, bool carry_in, bool *sum, bool *carry_out)
{
    (void)a, (void)b, (void)carry_in;
    *sum = *carry_out = false;
}

/* Sixteen columns, from the lowest bit to the highest. */
uint16_t add16(uint16_t a, uint16_t b, bool carry_in, bool *carry_out)
{
    (void)a, (void)b, (void)carry_in;
    *carry_out = false;
    return 0;
}

/* The sum of a and b, or b itself when copy_b is set. */
uint16_t alu(uint16_t a, uint16_t b, bool copy_b)
{
    (void)a, (void)b, (void)copy_b;
    return 0;
}
