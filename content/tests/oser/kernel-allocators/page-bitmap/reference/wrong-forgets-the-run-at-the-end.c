#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

enum { BITS = 64 };

struct frames {
    size_t count;
    size_t from; /* no word before this one has a free frame */
    uint64_t *used; /* one bit per frame, 1 when it is claimed or reserved */
    uint64_t *reserved; /* 1 when it is reserved */
};

static size_t words(size_t frames)
{
    return frames / BITS + (frames % BITS != 0);
}

static uint64_t bit(size_t frame)
{
    return UINT64_C(1) << frame % BITS;
}

static bool in_range(const struct frames *f, long frame)
{
    return frame >= 0 && (size_t)frame < f->count;
}

struct frames *frames_new(size_t count)
{
    struct frames *f = malloc(sizeof *f);
    if (!f)
        return NULL;
    f->count = count;
    f->from = 0;
    f->used = calloc(words(count), sizeof *f->used);
    f->reserved = calloc(words(count), sizeof *f->reserved);
    if (!f->used || !f->reserved) {
        free(f->used);
        free(f->reserved);
        free(f);
        return NULL;
    }
    return f;
}

bool frames_reserve(struct frames *f, long frame)
{
    if (!in_range(f, frame) || f->used[frame / BITS] & bit((size_t)frame))
        return false;
    f->used[frame / BITS] |= bit((size_t)frame);
    f->reserved[frame / BITS] |= bit((size_t)frame);
    return true;
}

long frames_claim(struct frames *f)
{
    for (size_t w = f->from; w < words(f->count); w++) {
        if (f->used[w] == UINT64_MAX)
            continue;
        f->from = w;
        size_t frame = w * BITS;
        while (f->used[w] & bit(frame))
            frame++;
        if (frame >= f->count) /* only bits behind the last frame are left */
            return -1;
        f->used[w] |= bit(frame);
        return (long)frame;
    }
    f->from = words(f->count);
    return -1;
}

bool frames_return(struct frames *f, long frame)
{
    if (!in_range(f, frame))
        return false;
    size_t w = (size_t)frame / BITS;
    if (!(f->used[w] & bit((size_t)frame)) || f->reserved[w] & bit((size_t)frame))
        return false;
    f->used[w] &= ~bit((size_t)frame);
    if (w < f->from)
        f->from = w;
    return true;
}

size_t frames_longest_run(const struct frames *f)
{
    size_t longest = 0, run = 0;
    for (size_t frame = 0; frame < f->count; frame++) {
        if (!(f->used[frame / BITS] & bit(frame))) {
            run++;
            continue;
        }
        if (run > longest)
            longest = run;
        run = 0;
    }
    return longest;
}

void frames_free(struct frames *f)
{
    if (!f)
        return;
    free(f->used);
    free(f->reserved);
    free(f);
}

int main(void)
{
    struct frames *f = frames_new(8);
    if (!f)
        return 1;
    frames_reserve(f, 0);
    frames_reserve(f, 4);
    printf("longest free run: %zu\n", frames_longest_run(f));
    long a = frames_claim(f);
    printf("claimed %ld, longest free run: %zu\n", a, frames_longest_run(f));
    printf("returned: %s\n", frames_return(f, a) ? "yes" : "no");
    printf("returned again: %s\n", frames_return(f, a) ? "yes" : "no");
    printf("the reserved one: %s\n", frames_return(f, 4) ? "yes" : "no");
    frames_free(f);
    return 0;
}
