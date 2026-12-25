#ifndef RING_H
#define RING_H
#include <stdbool.h>
#include <stddef.h>

/* A ring of integers for one thread that writes and one that reads. */
struct ring;

/* One slot always stays empty: the ring holds slots - 1 values. NULL when there is no memory. */
struct ring *ring_new(size_t slots);

/* Only for the writer. False when the ring is full. */
bool ring_push(struct ring *r, int value);

/* Only for the reader. False when the ring is empty. */
bool ring_pop(struct ring *r, int *value);

void ring_free(struct ring *r);
#endif
