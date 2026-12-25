#include <arpa/inet.h>
#include <errno.h>
#include <fcntl.h>
#include <netinet/in.h>
#include <poll.h>
#include <signal.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <time.h>
#include <unistd.h>

enum { QUEUE_FULL = 65536, QUEUE_LOW = 32768 };

struct queue {
    int todo;
};

struct queue *queue_new(void)
{
    return calloc(1, sizeof(struct queue));
}

void queue_free(struct queue *q)
{
    free(q);
}

/* How many bytes may come in now: 0 from QUEUE_FULL on, until fewer than QUEUE_LOW are left. */
size_t queue_wants(const struct queue *q)
{
    (void)q;
    return 0;
}

void queue_put(struct queue *q, const void *bytes, size_t n)
{
    (void)q, (void)bytes, (void)n;
}

/* The oldest bytes, and how many of them lie in one piece. */
const void *queue_next(const struct queue *q, size_t *n)
{
    (void)q;
    *n = 0;
    return NULL;
}

/* The n oldest bytes have been written. */
void queue_drop(struct queue *q, size_t n)
{
    (void)q, (void)n;
}

int main(int argc, char **argv)
{
    if (argc != 4) {
        fprintf(stderr, "usage: relay port reader-port milliseconds\n");
        return 2;
    }
    (void)argv;
    /* Connect to the reader, listen for senders, and let poll say who can go on. */
    return 0;
}
