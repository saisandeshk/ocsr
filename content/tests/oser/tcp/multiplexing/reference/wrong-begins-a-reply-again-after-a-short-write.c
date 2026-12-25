#include <arpa/inet.h>
#include <errno.h>
#include <fcntl.h>
#include <netinet/in.h>
#include <poll.h>
#include <signal.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <time.h>
#include <unistd.h>

/* ── The decoder of the exercise before ──────────────────────────────────── */

enum { FRAME_HEADER = 4, FRAME_LIMIT = 65536 };

/* One message, in one allocation, and its place in a queue. */
struct frame {
    struct frame *next;
    size_t length;
    unsigned char bytes[];
};

struct decoder {
    void (*deliver)(struct frame *f, void *context); /* which owns it from then on */
    void *context;
    unsigned char header[FRAME_HEADER];
    size_t have;       /* bytes of the header, or of the message once there is one */
    struct frame *now; /* the message that is being filled, NULL while the header is read */
};

/* Copies what is still missing of a part of the given size. Returns whether the part is complete. */
static bool fill(struct decoder *d, unsigned char *part, size_t size, const unsigned char **bytes, size_t *n)
{
    size_t take = size - d->have < *n ? size - d->have : *n;
    if (take > 0)
        memcpy(part + d->have, *bytes, take);
    d->have += take;
    *bytes += take;
    *n -= take;
    return d->have == size;
}

/* The next n bytes of the stream. Returns false when a length is over the limit. */
static bool decode(struct decoder *d, const unsigned char *bytes, size_t n)
{
    for (;;) {
        if (!d->now) {
            const unsigned char *h = d->header;
            if (n == 0 || !fill(d, d->header, FRAME_HEADER, &bytes, &n))
                return true;
            uint32_t length = (uint32_t)h[0] << 24 | (uint32_t)h[1] << 16 | (uint32_t)h[2] << 8 | h[3];
            if (length > FRAME_LIMIT || !(d->now = malloc(sizeof *d->now + length)))
                return false;
            d->now->length = length;
            d->have = 0;
        }
        if (!fill(d, d->now->bytes, d->now->length, &bytes, &n))
            return true;
        struct frame *done = d->now;
        d->now = NULL;
        d->have = 0;
        d->deliver(done, d->context);
    }
}

/* ── Clients ─────────────────────────────────────────────────────────────── */

enum {
    MOST_CLIENTS = 1000,
    MOST_WAITING = 256 * 1024, /* bytes of replies, after which a client is not read any more */
    PATIENCE = 30000,          /* milliseconds, for a client that takes none of its replies */
};

struct client {
    int fd;
    struct decoder in;
    struct frame *first, *last; /* the replies that are not completely sent */
    size_t sent;                /* of the first one, with its header */
    size_t waiting;             /* bytes in all of them */
    bool ended;                 /* nothing more is read from it */
    long long moved;            /* when it last took something, or had nothing to take */
};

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

/* A complete frame joins the replies of its client. */
static void reply(struct frame *f, void *context)
{
    struct client *c = context;
    if (!c->first)
        c->moved = now();
    f->next = NULL;
    *(c->first ? &c->last->next : &c->first) = f;
    c->last = f;
    c->waiting += FRAME_HEADER + f->length;
}

static struct client *client_new(int fd)
{
    struct client *c = calloc(1, sizeof *c);
    if (c) {
        c->fd = fd;
        c->in.deliver = reply;
        c->in.context = c;
    }
    return c;
}

static void client_free(struct client *c)
{
    for (struct frame *f = c->first, *next; f; f = next) {
        next = f->next;
        free(f);
    }
    free(c->in.now);
    close(c->fd);
    free(c);
}

/* Reads once, so that nobody is served for long while others wait. Returns false when the connection is broken. */
static bool take(struct client *c)
{
    unsigned char buffer[16384];
    ssize_t n = read(c->fd, buffer, sizeof buffer);
    if (n < 0)
        return not_now();
    if (n == 0 || !decode(&c->in, buffer, n))
        c->ended = true;
    return true;
}

/* Sends what the client takes of its replies now. Returns false when the connection is broken. */
static bool give(struct client *c)
{
    while (c->first) {
        struct frame *f = c->first;
        uint32_t n = (uint32_t)f->length;
        unsigned char header[FRAME_HEADER] = { n >> 24, n >> 16, n >> 8, n };
        ssize_t sent = c->sent < FRAME_HEADER
                           ? send(c->fd, header + c->sent, FRAME_HEADER - c->sent, f->length ? MSG_MORE : 0)
                           : send(c->fd, f->bytes + c->sent - FRAME_HEADER, FRAME_HEADER + f->length - c->sent, 0);
        if (sent < 0) {
            if (c->sent > FRAME_HEADER)
                c->sent = FRAME_HEADER;
            return not_now();
        }
        c->moved = now();
        c->sent += sent;
        c->waiting -= sent;
        if (c->sent == FRAME_HEADER + f->length) {
            c->first = f->next;
            c->sent = 0;
            free(f);
        }
    }
    return true;
}

/* ── The server ──────────────────────────────────────────────────────────── */

static int cannot(const char *what)
{
    fprintf(stderr, "multiplexing: %s: %s\n", what, strerror(errno));
    return 1;
}

/* Takes a new client if there is one. Returns NULL otherwise. */
static struct client *welcome(int listener)
{
    int fd = accept(listener, NULL, NULL);
    if (fd < 0)
        return NULL;
    fcntl(fd, F_SETFL, O_NONBLOCK); /* the listener's flags do not come along */
    fcntl(fd, F_SETFD, FD_CLOEXEC);
    struct client *c = client_new(fd);
    if (!c)
        close(fd);
    return c;
}

static int serve(int listener)
{
    static struct client *clients[MOST_CLIENTS];
    static struct pollfd p[1 + MOST_CLIENTS];
    int count = 0;
    for (;;) {
        bool waiting = false;
        p[0] = (struct pollfd){ .fd = count < MOST_CLIENTS ? listener : -1, .events = POLLIN };
        for (int i = 0; i < count; i++) {
            const struct client *c = clients[i];
            short wants = c->first ? POLLOUT : 0;
            if (!c->ended && c->waiting < MOST_WAITING)
                wants |= POLLIN;
            p[1 + i] = (struct pollfd){ .fd = c->fd, .events = wants };
            waiting |= c->first != NULL;
        }
        if (poll(p, 1 + count, waiting ? 1000 : -1) < 0 && errno != EINTR)
            return cannot("poll");
        long long t = now();
        for (int i = count - 1; i >= 0; i--) {
            struct client *c = clients[i];
            short is = p[1 + i].revents;
            bool stays = !(is & POLLERR);
            if (stays && is & POLLIN)
                stays = take(c);
            if (stays && c->first)
                stays = give(c);
            if (c->first ? t - c->moved > PATIENCE : c->ended)
                stays = false;
            if (!stays) {
                client_free(c);
                clients[i] = clients[--count];
            }
        }
        struct client *c = p[0].revents ? welcome(listener) : NULL;
        if (c)
            clients[count++] = c;
    }
}

int main(int argc, char **argv)
{
    if (argc != 2) {
        fprintf(stderr, "usage: multiplexing port\n");
        return 2;
    }
    signal(SIGPIPE, SIG_IGN);
    int listener = socket(AF_INET, SOCK_STREAM, 0), on = 1;
    if (listener < 0)
        return cannot("socket");
    setsockopt(listener, SOL_SOCKET, SO_REUSEADDR, &on, sizeof on);
    struct sockaddr_in here = {
        .sin_family = AF_INET,
        .sin_port = htons(atoi(argv[1])),
        .sin_addr.s_addr = htonl(INADDR_LOOPBACK),
    };
    if (bind(listener, (struct sockaddr *)&here, sizeof here) < 0 || listen(listener, 256) < 0)
        return cannot(argv[1]);
    fcntl(listener, F_SETFL, O_NONBLOCK);
    return serve(listener);
}
