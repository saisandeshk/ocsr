#include "hex.h"

int format_hex(const unsigned char *bytes, size_t size, char *to, size_t room)
{
    static const char digits[] = "0123456789abcdef";
    /* Two digits and one more for each byte: a space, or the zero after the last one. */
    if (room == 0 || size > room / 3)
        return -1;
    for (size_t i = 0; i < size; i++) {
        *to++ = digits[bytes[i] >> 4];
        *to++ = digits[bytes[i] & 15];
        *to++ = ' ';
    }
    to[size ? -1 : 0] = '\0';
    return 0;
}
