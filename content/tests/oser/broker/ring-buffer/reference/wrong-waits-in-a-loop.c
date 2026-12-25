#include <errno.h>
#include <semaphore.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <sys/wait.h>
#include <unistd.h>

struct ring {
    sem_t free;  /* slots that can be written */
    sem_t ready; /* events that can be read */
    size_t slots;
    size_t write; /* the next slot to write, only used by the writer */
    size_t read;  /* the next slot to read, only used by the reader */
    int events[]; /* right behind the rest, so that no address has to be kept */
};

/* How many bytes a ring with so many slots takes, slots included. */
size_t ring_size(size_t slots)
{
    return sizeof(struct ring) + slots * sizeof(int);
}

/* Makes an empty ring of memory that several processes share. */
void ring_init(struct ring *r, size_t slots)
{
    const int between_processes = 1;
    sem_init(&r->free, between_processes, slots);
    sem_init(&r->ready, between_processes, 0);
    r->slots = slots;
    r->write = r->read = 0;
}

int ring_put(struct ring *r, int event)
{
    while (sem_trywait(&r->free) < 0)
        if (errno == EINTR)
            return -1;
    r->events[r->write] = event;
    r->write = (r->write + 1) % r->slots;
    sem_post(&r->ready); /* not before the event is there */
    return 0;
}

int ring_take(struct ring *r, int *event)
{
    while (sem_trywait(&r->ready) < 0)
        if (errno == EINTR)
            return -1;
    *event = r->events[r->read];
    r->read = (r->read + 1) % r->slots;
    sem_post(&r->free); /* not before the event is copied */
    return 0;
}

int main(void)
{
    enum { SLOTS = 2, EVENTS = 5 };
    struct ring *r = mmap(NULL, ring_size(SLOTS), PROT_READ | PROT_WRITE, MAP_SHARED | MAP_ANONYMOUS, -1, 0);
    if (r == MAP_FAILED) {
        perror("mmap");
        return 1;
    }
    ring_init(r, SLOTS);

    pid_t reader = fork();
    if (reader < 0) {
        perror("fork");
        return 1;
    }
    if (reader == 0) {
        for (int i = 0, event; i < EVENTS; i++) {
            while (ring_take(r, &event) < 0)
                ; /* interrupted, but nobody asked for the end */
            printf("%d%c", event, i + 1 < EVENTS ? ' ' : '\n');
        }
        return 0;
    }
    for (int i = 1; i <= EVENTS; i++)
        while (ring_put(r, i) < 0)
            ;
    waitpid(reader, NULL, 0);
    return 0;
}
