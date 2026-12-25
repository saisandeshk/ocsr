#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

struct frames {
    size_t count;
    uint8_t *used; /* one byte per frame, 1 when it is claimed, 2 when it is reserved */
};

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
    f->used = calloc(count, 1);
    if (!f->used) {
        free(f);
        return NULL;
    }
    return f;
}

bool frames_reserve(struct frames *f, long frame)
{
    if (!in_range(f, frame) || f->used[frame])
        return false;
    f->used[frame] = 2;
    return true;
}

long frames_claim(struct frames *f)
{
    for (size_t frame = 0; frame < f->count; frame++)
        if (!f->used[frame]) {
            f->used[frame] = 1;
            return (long)frame;
        }
    return -1;
}

bool frames_return(struct frames *f, long frame)
{
    if (!in_range(f, frame) || f->used[frame] != 1)
        return false;
    f->used[frame] = 0;
    return true;
}

size_t frames_longest_run(const struct frames *f)
{
    size_t longest = 0, run = 0;
    for (size_t frame = 0; frame < f->count; frame++) {
        run = f->used[frame] ? 0 : run + 1;
        if (run > longest)
            longest = run;
    }
    return longest;
}

void frames_free(struct frames *f)
{
    if (!f)
        return;
    free(f->used);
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
