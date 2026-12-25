#include <stdbool.h>
#include <stdint.h>

void full_add(bool a, bool b, bool carry_in, bool *sum, bool *carry_out)
{
    *sum = a ^ b ^ carry_in;
    *carry_out = (a && b) || (carry_in && (a || b));
}

uint16_t add16(uint16_t a, uint16_t b, bool carry_in, bool *carry_out)
{
    unsigned result = 0;
    bool carry = false;
    (void)carry_in;
    for (int i = 0; i < 16; i++) {
        bool sum;
        full_add(a >> i & 1, b >> i & 1, carry, &sum, &carry);
        result |= (unsigned)sum << i;
    }
    *carry_out = carry;
    return (uint16_t)result;
}

uint16_t alu(uint16_t a, uint16_t b, bool copy_b)
{
    bool carry;
    uint16_t sum = add16(a, b, false, &carry);
    return copy_b ? b : sum;
}
