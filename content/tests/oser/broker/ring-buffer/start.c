#include <errno.h>
#include <semaphore.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <sys/wait.h>
#include <unistd.h>

struct ring {
    size_t slots;
    /* what both processes have to know, and the events themselves */
};

/* How many bytes a ring with so many slots takes, slots included. */
size_t ring_size(size_t slots)
{
    return sizeof(struct ring) + slots * sizeof(int);
}

/* Makes an empty ring of memory that several processes share. */
void ring_init(struct ring *r, size_t slots)
{
    r->slots = slots;
}

/* Puts an event behind the others. While there is no room, it waits.
   Returns 0, or -1 when a signal interrupted the wait: then the event is not in the ring. */
int ring_put(struct ring *r, int event)
{
    (void)r, (void)event;
    return -1;
}

/* Takes the oldest event out. While there is none, it waits.
   Returns 0, or -1 when a signal interrupted the wait: then no event is taken. */
int ring_take(struct ring *r, int *event)
{
    (void)r, (void)event;
    return -1;
}

int main(void)
{
    /* Share a ring of two slots with a child. It reads the events that you write. */
    return 0;
}
