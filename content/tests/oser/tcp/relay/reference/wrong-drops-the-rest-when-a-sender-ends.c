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

/* ── The queue ───────────────────────────────────────────────────────────── */

enum { QUEUE_FULL = 65536, QUEUE_LOW = 32768 };

/* A ring: the oldest byte is at `first`, and behind the last place comes the first again. */
struct queue {
    size_t first, count;
    bool paused;
    unsigned char bytes[QUEUE_FULL];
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
    return q->paused ? 0 : QUEUE_FULL - q->count;
}

void queue_put(struct queue *q, const void *bytes, size_t n)
{
    size_t end = (q->first + q->count) % QUEUE_FULL, before = QUEUE_FULL - end;
    if (before > n)
        before = n;
    memcpy(q->bytes + end, bytes, before);
    memcpy(q->bytes, (const unsigned char *)bytes + before, n - before);
    q->count += n;
    if (q->count == QUEUE_FULL)
        q->paused = true;
}

/* The oldest bytes, and how many of them lie in one piece. */
const void *queue_next(const struct queue *q, size_t *n)
{
    size_t before = QUEUE_FULL - q->first;
    *n = q->count < before ? q->count : before;
    return q->bytes + q->first;
}

/* The n oldest bytes have been written. */
void queue_drop(struct queue *q, size_t n)
{
    q->first = (q->first + n) % QUEUE_FULL;
    q->count -= n;
    if (q->count < QUEUE_LOW)
        q->paused = false;
}

/* ── The relay ───────────────────────────────────────────────────────────── */

enum { MOST_SENDERS = 512 };

struct sender {
    int fd;
    long long last; /* when it last sent something */
};

struct relay {
    int listener, reader;
    long long patience, reader_last; /* when the reader last took something, or had nothing to take */
    struct queue *queue;
    struct sender senders[MOST_SENDERS];
    int count;
};

static int cannot(const char *what)
{
    fprintf(stderr, "relay: %s: %s\n", what, strerror(errno));
    return 1;
}

/* Milliseconds on a clock that nobody can set. */
static long long now(void)
{
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec * 1000LL + t.tv_nsec / 1000000;
}

/* Whether a failed call means no more than "not now". */
static bool not_now(void)
{
    return errno == EAGAIN || errno == EWOULDBLOCK || errno == EINTR;
}

static size_t waiting(const struct relay *r)
{
    size_t n;
    queue_next(r->queue, &n);
    return n;
}

static void welcome(struct relay *r)
{
    while (r->count < MOST_SENDERS) {
        int fd = accept(r->listener, NULL, NULL);
        if (fd < 0)
            return;
        fcntl(fd, F_SETFL, O_NONBLOCK);
        fcntl(fd, F_SETFD, FD_CLOEXEC);
        r->senders[r->count++] = (struct sender){ fd, now() };
    }
}

/* Takes what a sender has, as far as there is room. Returns false when it is gone. */
static bool take(struct relay *r, struct sender *s)
{
    unsigned char buffer[16384];
    size_t wants = queue_wants(r->queue);
    if (wants == 0)
        return true;
    ssize_t n = read(s->fd, buffer, wants < sizeof buffer ? wants : sizeof buffer);
    if (n == 0)
        queue_drop(r->queue, r->queue->count);
    if (n <= 0)
        return n < 0 && not_now();
    s->last = now();
    if (waiting(r) == 0)
        r->reader_last = s->last; /* until now there was nothing for it to take */
    queue_put(r->queue, buffer, n);
    return true;
}

/* Gives the reader what it takes. Returns false when it is gone. */
static bool give(struct relay *r)
{
    size_t n;
    const void *bytes = queue_next(r->queue, &n);
    if (n == 0)
        return true;
    ssize_t written = write(r->reader, bytes, n);
    if (written < 0)
        return not_now();
    queue_drop(r->queue, written);
    r->reader_last = now();
    return true;
}

/* The reader has nothing to say. Something to read from it is its end. */
static bool is_there(struct relay *r)
{
    char waste[256];
    ssize_t n = read(r->reader, waste, sizeof waste);
    return n > 0 || (n < 0 && not_now());
}

/* How long poll may wait: until the first of them has used up the patience. */
static int time_left(const struct relay *r)
{
    long long first = waiting(r) > 0 ? r->reader_last : -1, t = now();
    for (int i = 0; i < r->count && queue_wants(r->queue) > 0; i++)
        if (first < 0 || r->senders[i].last < first)
            first = r->senders[i].last;
    if (first < 0)
        return -1;
    return first + r->patience > t ? (int)(first + r->patience - t) : 0;
}

static int run(struct relay *r)
{
    for (;;) {
        struct pollfd p[2 + MOST_SENDERS];
        int count = r->count;
        bool open = queue_wants(r->queue) > 0;
        p[0] = (struct pollfd){ .fd = r->reader, .events = POLLIN | (waiting(r) > 0 ? POLLOUT : 0) };
        p[1] = (struct pollfd){ .fd = count < MOST_SENDERS ? r->listener : -1, .events = POLLIN };
        /* While the queue is paused the senders are left out: poll would report a broken connection without being asked. */
        for (int i = 0; i < count; i++)
            p[2 + i] = (struct pollfd){ .fd = open ? r->senders[i].fd : -1, .events = POLLIN };
        if (poll(p, 2 + count, time_left(r)) < 0) {
            if (errno == EINTR)
                continue;
            return cannot("poll");
        }
        if ((p[0].revents & (POLLIN | POLLHUP | POLLERR) && !is_there(r)) || (p[0].revents & POLLOUT && !give(r))) {
            fprintf(stderr, "relay: the reader has gone\n");
            return 1;
        }
        long long t = now();
        if (waiting(r) > 0 && t - r->reader_last >= r->patience) {
            fprintf(stderr, "relay: the reader takes nothing any more\n");
            return 1;
        }
        /* From the last to the first, so that one that left is replaced by one already seen. */
        for (int i = count - 1; i >= 0; i--) {
            struct sender *s = &r->senders[i];
            bool stays = p[2 + i].revents ? take(r, s) : !open || t - s->last < r->patience;
            if (!stays) {
                close(s->fd);
                *s = r->senders[--r->count];
            }
        }
        if (p[1].revents)
            welcome(r);
    }
}

/* A socket, and the address of 127.0.0.1 with this port. */
static int open_socket(const char *port, struct sockaddr_in *at)
{
    *at = (struct sockaddr_in){
        .sin_family = AF_INET,
        .sin_port = htons(atoi(port)),
        .sin_addr.s_addr = htonl(INADDR_LOOPBACK),
    };
    int fd = socket(AF_INET, SOCK_STREAM, 0);
    if (fd >= 0)
        fcntl(fd, F_SETFD, FD_CLOEXEC);
    return fd;
}

int main(int argc, char **argv)
{
    static struct relay r;
    struct sockaddr_in at;
    int on = 1;
    if (argc != 4) {
        fprintf(stderr, "usage: relay port reader-port milliseconds\n");
        return 2;
    }
    signal(SIGPIPE, SIG_IGN);
    r.patience = atoll(argv[3]);
    r.queue = queue_new();
    if (!r.queue)
        return cannot("memory");
    r.reader = open_socket(argv[2], &at);
    if (r.reader < 0 || connect(r.reader, (struct sockaddr *)&at, sizeof at) < 0)
        return cannot("the reader");
    r.listener = open_socket(argv[1], &at);
    if (r.listener >= 0)
        setsockopt(r.listener, SOL_SOCKET, SO_REUSEADDR, &on, sizeof on);
    if (r.listener < 0 || bind(r.listener, (struct sockaddr *)&at, sizeof at) < 0 || listen(r.listener, 64) < 0)
        return cannot("listening");
    fcntl(r.reader, F_SETFL, O_NONBLOCK);
    fcntl(r.listener, F_SETFL, O_NONBLOCK);
    return run(&r);
}
