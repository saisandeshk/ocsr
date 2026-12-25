#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { FRAME_LIMIT = 65536 };

/* One message, in one allocation. */
struct frame {
    size_t length;
    unsigned char bytes[];
};

struct decoder {
    int todo;
};

/* Every complete message goes to `deliver`, which owns it from then on. */
struct decoder *decoder_new(void (*deliver)(struct frame *f, void *context), void *context)
{
    (void)deliver, (void)context;
    return NULL;
}

/* The next n bytes of the stream. Returns false once a length was over the limit. */
bool decoder_feed(struct decoder *d, const void *bytes, size_t n)
{
    (void)d, (void)bytes, (void)n;
    return false;
}

/* Whether the stream may end here. */
bool decoder_ended(const struct decoder *d)
{
    (void)d;
    return false;
}

void decoder_free(struct decoder *d)
{
    (void)d;
}

int main(void)
{
    /* Read frames from standard input, and print each payload on a line of its own. */
    return 0;
}
