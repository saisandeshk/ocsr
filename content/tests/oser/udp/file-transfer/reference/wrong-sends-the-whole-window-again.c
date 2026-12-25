#include <arpa/inet.h>
#include <errno.h>
#include <netinet/in.h>
#include <poll.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/random.h>
#include <sys/socket.h>
#include <time.h>
#include <unistd.h>

enum { HEADER = 11, CHUNK = 1024, WINDOW = 8, ATTEMPTS = 4, FIRST_WAIT = 100, SILENCE = 1000 };

static int cannot(const char *what)
{
    fprintf(stderr, "transfer: %s: %s\n", what, strerror(errno));
    return 1;
}

static long long now(void)
{
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec * 1000LL + t.tv_nsec / 1000000;
}

/* ── Datagrams ───────────────────────────────────────────────────────────── */

struct header {
    char kind; /* 'D' or 'A' */
    uint32_t transfer, number;
    uint16_t length;
};

static void write_header(unsigned char *to, struct header h)
{
    uint32_t transfer = htonl(h.transfer), number = htonl(h.number);
    uint16_t length = htons(h.length);
    to[0] = h.kind;
    memcpy(to + 1, &transfer, 4);
    memcpy(to + 5, &number, 4);
    memcpy(to + 9, &length, 2);
}

/* Whether these bytes are a well-formed datagram of this kind. */
static bool read_header(const unsigned char *from, ssize_t size, char kind, struct header *h)
{
    if (size < HEADER || from[0] != kind)
        return false;
    h->kind = kind;
    memcpy(&h->transfer, from + 1, 4);
    memcpy(&h->number, from + 5, 4);
    memcpy(&h->length, from + 9, 2);
    h->transfer = ntohl(h->transfer);
    h->number = ntohl(h->number);
    h->length = ntohs(h->length);
    return h->number > 0 && h->length <= (kind == 'D' ? CHUNK : 0) && size == HEADER + h->length;
}

/* ── The sender ──────────────────────────────────────────────────────────── */

struct outgoing {
    unsigned char data[HEADER + CHUNK];
    size_t size;
    bool confirmed;
    int attempts;
    long long due; /* when it is sent again */
};

struct sender {
    int fd;
    FILE *file;
    uint32_t transfer;
    uint32_t oldest, next; /* the chunks from oldest to next - 1 are under way */
    uint32_t last;         /* the number of the last chunk, or 0 while it is not known */
    struct outgoing window[WINDOW]; /* chunk n has the place n % WINDOW */
};

static void transmit(struct sender *s, struct outgoing *o)
{
    /* What cannot be sent now is like one that was lost. */
    send(s->fd, o->data, o->size, 0);
    o->due = now() + (FIRST_WAIT << o->attempts++);
}

/* Reads and sends as many chunks as the window allows. */
static bool fill(struct sender *s)
{
    while (s->next < s->oldest + WINDOW && s->last == 0) {
        struct outgoing *o = &s->window[s->next % WINDOW];
        size_t length = fread(o->data + HEADER, 1, CHUNK, s->file);
        if (ferror(s->file))
            return false;
        write_header(o->data, (struct header){ 'D', s->transfer, s->next, length });
        o->size = HEADER + length;
        o->confirmed = false;
        o->attempts = 0;
        if (length < CHUNK)
            s->last = s->next;
        s->next++;
        transmit(s, o);
    }
    return true;
}

static void hear(struct sender *s)
{
    unsigned char data[HEADER + 1];
    struct header h;
    ssize_t size = recv(s->fd, data, sizeof data, 0);
    if (!read_header(data, size, 'A', &h) || h.transfer != s->transfer || h.number < s->oldest || h.number >= s->next)
        return;
    s->window[h.number % WINDOW].confirmed = true;
    while (s->oldest < s->next && s->window[s->oldest % WINDOW].confirmed)
        s->oldest++;
}

/* The chunk under way that is to be sent again first. */
static struct outgoing *first_due(struct sender *s)
{
    struct outgoing *first = NULL;
    for (uint32_t n = s->oldest; n < s->next; n++) {
        struct outgoing *o = &s->window[n % WINDOW];
        if (!o->confirmed && (!first || o->due < first->due))
            first = o;
    }
    return first;
}

/* Sends the file, and returns when all of it is acknowledged. */
static int usend(const char *address, int port, const char *path)
{
    struct sender s = { .oldest = 1, .next = 1 };
    struct sockaddr_in to = { .sin_family = AF_INET, .sin_port = htons(port) };
    if (inet_pton(AF_INET, address, &to.sin_addr) != 1) {
        fprintf(stderr, "transfer: %s is not an IPv4 address\n", address);
        return 1;
    }
    s.file = fopen(path, "rb");
    if (!s.file)
        return cannot(path);
    s.fd = socket(AF_INET, SOCK_DGRAM, 0);
    /* Once it is connected, the socket hears nobody but the receiver. */
    if (s.fd < 0 || connect(s.fd, (struct sockaddr *)&to, sizeof to) < 0)
        return cannot(address);
    if (getrandom(&s.transfer, sizeof s.transfer, 0) != sizeof s.transfer)
        return cannot("choosing an identifier");
    while (s.last == 0 || s.oldest <= s.last) {
        if (!fill(&s))
            return cannot(path);
        struct outgoing *o = first_due(&s);
        long long left = o->due - now();
        struct pollfd p = { .fd = s.fd, .events = POLLIN };
        /* What has arrived is heard before a chunk counts as lost. */
        if (poll(&p, 1, left > 0 ? left : 0) > 0) {
            hear(&s);
        } else if (o->due <= now()) {
            if (o->attempts == ATTEMPTS) {
                fprintf(stderr, "transfer: %s: the receiver does not answer\n", path);
                return 1;
            }
            for (uint32_t n = s.oldest; n < s.next; n++)
                transmit(&s, &s.window[n % WINDOW]);
        }
    }
    fclose(s.file);
    close(s.fd);
    return 0;
}

/* ── The receiver ────────────────────────────────────────────────────────── */

struct incoming {
    bool here;
    uint16_t length;
    unsigned char data[CHUNK];
};

struct receiver {
    FILE *file;
    bool complete;
    uint32_t next;                  /* the lowest number that is missing */
    struct incoming window[WINDOW]; /* chunk n has the place n % WINDOW */
};

/* Writes everything up to the next gap. */
static bool write_out(struct receiver *r)
{
    for (struct incoming *i; !r->complete && (i = &r->window[r->next % WINDOW])->here; r->next++) {
        i->here = false;
        if (fwrite(i->data, 1, i->length, r->file) != i->length)
            return false;
        if (i->length < CHUNK) {
            r->complete = true;
            if (fclose(r->file) != 0)
                return false;
        }
    }
    return true;
}

/* Writes the file that comes. */
static int urecv(int port, const char *path)
{
    struct receiver r = { .next = 1 };
    struct sockaddr_in here = {
        .sin_family = AF_INET,
        .sin_port = htons(port),
        .sin_addr.s_addr = htonl(INADDR_LOOPBACK),
    };
    int fd = socket(AF_INET, SOCK_DGRAM, 0);
    if (fd < 0 || bind(fd, (struct sockaddr *)&here, sizeof here) < 0)
        return cannot("waiting on this port");
    r.file = fopen(path, "wb");
    if (!r.file)
        return cannot(path);
    struct sockaddr_in peer = { 0 };
    uint32_t transfer = 0;
    bool begun = false;
    long long end = 0;
    for (;;) {
        long long left = end - now();
        struct pollfd p = { .fd = fd, .events = POLLIN };
        if (begun && left <= 0)
            break;
        if (poll(&p, 1, begun ? (int)left : -1) <= 0)
            continue;
        unsigned char data[HEADER + CHUNK + 1]; /* one byte more tells that it was too long */
        struct sockaddr_in from;
        socklen_t length = sizeof from;
        struct header h;
        ssize_t size = recvfrom(fd, data, sizeof data, 0, (struct sockaddr *)&from, &length);
        if (!read_header(data, size, 'D', &h) || h.number >= r.next + WINDOW)
            continue;
        if (!begun) {
            begun = true;
            peer = from;
            transfer = h.transfer;
        }
        if (h.transfer != transfer || from.sin_port != peer.sin_port || from.sin_addr.s_addr != peer.sin_addr.s_addr)
            continue;
        end = now() + SILENCE;
        struct incoming *i = &r.window[h.number % WINDOW];
        if (h.number >= r.next) {
            if (r.complete)
                continue;
            i->here = true;
            i->length = h.length;
            memcpy(i->data, data + HEADER, h.length);
            if (!write_out(&r))
                return cannot(path);
        }
        write_header(data, (struct header){ 'A', transfer, h.number, 0 });
        sendto(fd, data, HEADER, 0, (struct sockaddr *)&from, length);
    }
    if (r.complete)
        return 0;
    fprintf(stderr, "transfer: %s: the transfer broke off\n", path);
    return 1;
}

int main(int argc, char **argv)
{
    if (argc == 5 && strcmp(argv[1], "usend") == 0)
        return usend(argv[2], atoi(argv[3]), argv[4]);
    if (argc == 4 && strcmp(argv[1], "urecv") == 0)
        return urecv(atoi(argv[2]), argv[3]);
    fprintf(stderr, "usage: transfer usend address port file | transfer urecv port file\n");
    return 2;
}
