#ifndef HEX_H
#define HEX_H
#include <stddef.h>

#ifdef __cplusplus
extern "C" {
#endif

/* Writes the bytes as text, "48 69", with a zero at the end. Returns 0, or -1 when that does not fit into `room` characters. */
int format_hex(const unsigned char *bytes, size_t size, char *to, size_t room);

#ifdef __cplusplus
}
#endif
#endif
