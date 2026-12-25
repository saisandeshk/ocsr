#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>

/* Adds up the bytes at these offsets. False when one of them is not inside the array:
   then *sum is as it was. */
bool sum_trace(const unsigned char *bytes, size_t size, const size_t *offsets, size_t n, uint64_t *sum)
{
    (void)bytes, (void)size, (void)offsets, (void)n, (void)sum;
    return false;
}

/* The same with two independent partial sums. */
bool sum_trace_split(const unsigned char *bytes, size_t size, const size_t *offsets, size_t n,
                     uint64_t *sum)
{
    (void)bytes, (void)size, (void)offsets, (void)n, (void)sum;
    return false;
}

int main(void)
{
    static const unsigned char bytes[] = { 2, 5, 8 };
    (void)bytes;
    /* Read offsets from standard input and print the sum of their bytes. */
    return 0;
}
