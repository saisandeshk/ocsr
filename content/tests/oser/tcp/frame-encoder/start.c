#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { FRAME_HEADER = 4, FRAME_LIMIT = 65536 };

/* Writes the frame of a payload to `to`, which has room for the header and the payload.
   Returns the size of the frame, or 0 when the payload is longer than FRAME_LIMIT. */
size_t frame_encode(const void *payload, size_t length, unsigned char *to)
{
    (void)payload, (void)length, (void)to;
    return 0;
}

int main(void)
{
    /* Read the payload from standard input, and write its frame to standard output. */
    return 0;
}
