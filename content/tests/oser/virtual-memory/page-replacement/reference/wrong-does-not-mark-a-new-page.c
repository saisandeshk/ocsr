#include <stdbool.h>
#include <stddef.h>
#include <stdio.h>
#include <string.h>

enum { FRAMES = 3 };

/* A policy sees frames, not pages. It hears of every access, and is asked for a frame when all are full. */
struct policy {
    const char *name;
    void (*accessed)(void *state, size_t frame);
    size_t (*victim)(void *state);
};

struct fifo {
    size_t oldest;
};

static void fifo_accessed(void *state, size_t frame)
{
    (void)state, (void)frame; /* only the order of arrival counts */
}

static size_t fifo_victim(void *state)
{
    /* Frames are filled in order and replaced in the same order: the oldest page moves in a circle. */
    struct fifo *f = state;
    size_t frame = f->oldest;
    f->oldest = (frame + 1) % FRAMES;
    return frame;
}

struct clock {
    bool marked[FRAMES];
    size_t hand;
};

static void clock_accessed(void *state, size_t frame)
{
    ((struct clock *)state)->marked[frame] = true;
}

static size_t clock_victim(void *state)
{
    struct clock *c = state;
    while (c->marked[c->hand]) {
        c->marked[c->hand] = false;
        c->hand = (c->hand + 1) % FRAMES;
    }
    size_t frame = c->hand;
    c->hand = (frame + 1) % FRAMES;
    return frame;
}

static const struct policy fifo_policy = { "fifo", fifo_accessed, fifo_victim };
static const struct policy clock_policy = { "clock", clock_accessed, clock_victim };

static void replay(const struct policy *p, void *state)
{
    long frames[FRAMES], page;
    size_t used = 0, misses = 0;
    while (scanf("%ld", &page) == 1) {
        size_t frame = 0;
        while (frame < used && frames[frame] != page) {
            frame++;
        }
        if (frame == used) {
            misses++;
            if (used < FRAMES) {
                used++;
            } else {
                frame = p->victim(state);
                printf("%ld replaces %ld\n", page, frames[frame]);
            }
            frames[frame] = page;
        } else {
            p->accessed(state, frame);
        }
    }
    printf("misses %zu\n", misses);
}

int main(int argc, char **argv)
{
    struct fifo fifo = { 0 };
    struct clock clock = { 0 };
    if (argc == 2 && strcmp(argv[1], fifo_policy.name) == 0) {
        replay(&fifo_policy, &fifo);
    } else if (argc == 2 && strcmp(argv[1], clock_policy.name) == 0) {
        replay(&clock_policy, &clock);
    } else {
        fputs("usage: replace fifo|clock\n", stderr);
        return 2;
    }
    return 0;
}
