#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { FRAME_HEADER = 4, FRAME_LIMIT = 65536 };

/* Writes the frame of a payload to `to`, which has room for the header and the payload.
   Returns the size of the frame, or 0 when the payload is longer than FRAME_LIMIT. */
size_t frame_encode(const void *payload, size_t length, unsigned char *to)
{
    if (length > FRAME_LIMIT)
        return 0;
    uint32_t n = (uint32_t)length;
    to[0] = n >> 24;
    to[1] = n >> 16;
    to[2] = n >> 8;
    to[3] = n;
    memcpy(to + FRAME_HEADER, payload, length);
    return FRAME_HEADER + length;
}

int main(void)
{
    /* One byte more than the limit, to tell an input that is too long from one that is just long enough. */
    static unsigned char payload[FRAME_LIMIT + 1], frame[FRAME_HEADER + FRAME_LIMIT];
    size_t length = strlen(fgets((char *)payload, sizeof payload, stdin) ? (char *)payload : "");
    if (ferror(stdin)) {
        perror("frame-encoder");
        return 1;
    }
    size_t size = frame_encode(payload, length, frame);
    if (size == 0) {
        fprintf(stderr, "frame-encoder: the input is longer than %d bytes\n", FRAME_LIMIT);
        return 1;
    }
    if (fwrite(frame, 1, size, stdout) != size || fflush(stdout) != 0) {
        perror("frame-encoder");
        return 1;
    }
    return 0;
}
