/* counter <threads> <events>: counts in several threads with one atomic counter. */
#include <pthread.h>
#include <stdatomic.h>
#include <stdio.h>
#include <stdlib.h>

struct work {
    atomic_long *total;
    long events;
};

static void *record(void *p)
{
    const struct work *w = p;
    /* Relaxed is enough: the count publishes nothing else, and it is read after all threads were joined. */
    for (long i = 0; i < w->events; i++)
        atomic_fetch_add_explicit(w->total, 1, memory_order_relaxed);
    return NULL;
}

int main(int argc, char **argv)
{
    int threads = argc == 3 ? atoi(argv[1]) : 0;
    if (threads < 1) {
        fprintf(stderr, "usage: counter threads events\n");
        return 2;
    }
    atomic_long total = 0;
    struct work w = { &total, atol(argv[2]) };
    pthread_t *ids = malloc((size_t)threads * sizeof *ids);
    int started = 0;
    while (ids && started < threads && pthread_create(&ids[started], NULL, record, &w) == 0)
        started++;
    for (int i = 0; i < started; i++)
        pthread_join(ids[i], NULL);
    free(ids);
    if (started < threads) {
        fprintf(stderr, "counter: only %d threads could be started\n", started);
        return 1;
    }
    printf("%ld\n", atomic_load(&total));
}
