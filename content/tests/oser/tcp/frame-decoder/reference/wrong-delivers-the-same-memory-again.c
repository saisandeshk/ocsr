#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { FRAME_HEADER = 4, FRAME_LIMIT = 65536 };

/* One message, in one allocation. */
struct frame {
    size_t length;
    unsigned char bytes[];
};

struct decoder {
    void (*deliver)(struct frame *f, void *context);
    void *context;
    unsigned char header[FRAME_HEADER];
    size_t have;       /* bytes of the header, or of the message once there is one */
    struct frame *now; /* the message that is being filled, NULL while the header is read */
    bool refused;
};

/* Every complete message goes to `deliver`, which owns it from then on. */
struct decoder *decoder_new(void (*deliver)(struct frame *f, void *context), void *context)
{
    struct decoder *d = calloc(1, sizeof *d);
    if (d) {
        d->deliver = deliver;
        d->context = context;
    }
    return d;
}

/* Copies what is still missing of a part of the given size. Returns whether the part is complete. */
static bool fill(struct decoder *d, unsigned char *part, size_t size, const unsigned char **bytes, size_t *n)
{
    size_t take = size - d->have < *n ? size - d->have : *n;
    if (take > 0)
        memcpy(part + d->have, *bytes, take);
    d->have += take;
    *bytes += take;
    *n -= take;
    return d->have == size;
}

/* The next n bytes of the stream. Returns false once a length was over the limit. */
bool decoder_feed(struct decoder *d, const void *data, size_t n)
{
    const unsigned char *bytes = data;
    while (!d->refused) {
        if (!d->now) {
            const unsigned char *h = d->header;
            if (n == 0 || !fill(d, d->header, FRAME_HEADER, &bytes, &n))
                return true;
            uint32_t length = (uint32_t)h[0] << 24 | (uint32_t)h[1] << 16 | (uint32_t)h[2] << 8 | h[3];
            if (length <= FRAME_LIMIT)
                d->now = malloc(sizeof *d->now + length);
            if (!d->now) {
                d->refused = true;
                break;
            }
            d->now->length = length;
            d->have = 0;
        }
        /* An empty message is complete without another byte. */
        if (!fill(d, d->now->bytes, d->now->length, &bytes, &n))
            return true;
        static struct frame *last;
        struct frame *done = d->now;
        if (last && last->length >= done->length) {
            memcpy(last, done, sizeof *done + done->length);
            free(done);
            done = last;
        }
        last = done;
        d->now = NULL;
        d->have = 0;
        d->deliver(done, d->context);
    }
    return false;
}

/* Whether the stream may end here. */
bool decoder_ended(const struct decoder *d)
{
    return !d->refused && !d->now && d->have == 0;
}

void decoder_free(struct decoder *d)
{
    if (!d)
        return;
    free(d->now);
    free(d);
}

static void print(struct frame *f, void *context)
{
    (void)context;
    fwrite(f->bytes, 1, f->length, stdout);
    putchar('\n');
    free(f);
}

int main(void)
{
    unsigned char buffer[4096];
    struct decoder *d = decoder_new(print, NULL);
    if (!d) {
        perror("frame-decoder");
        return 1;
    }
    bool ok = true;
    for (size_t n; ok && (n = fread(buffer, 1, sizeof buffer, stdin)) > 0;)
        ok = decoder_feed(d, buffer, n);
    if (!ok)
        fprintf(stderr, "frame-decoder: a message is longer than %d bytes\n", FRAME_LIMIT);
    else if (!(ok = decoder_ended(d)))
        fprintf(stderr, "frame-decoder: the input ends in the middle of a frame\n");
    decoder_free(d);
    return ok ? 0 : 1;
}
