#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

struct frames {
    int todo;
};

/* Frames 0 to count - 1, all free. NULL when there is no memory. */
struct frames *frames_new(size_t count)
{
    (void)count;
    return NULL;
}

/* Sets a free frame aside for good. False when it is not free, or there is no such frame. */
bool frames_reserve(struct frames *f, long frame)
{
    (void)f, (void)frame;
    return false;
}

/* Claims a free frame and returns its number, or -1 when none is free. */
long frames_claim(struct frames *f)
{
    (void)f;
    return -1;
}

/* Returns a claimed frame. False when it is free, reserved, or there is no such frame. */
bool frames_return(struct frames *f, long frame)
{
    (void)f, (void)frame;
    return false;
}

/* The length of the longest run of free frames, 0 when none is free. */
size_t frames_longest_run(const struct frames *f)
{
    (void)f;
    return 0;
}

void frames_free(struct frames *f)
{
    (void)f;
}

int main(void)
{
    /* Eight frames, 0 and 4 reserved: how long is the longest free run? */
    return 0;
}
