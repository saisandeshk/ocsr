#include <arpa/inet.h>
#include <errno.h>
#include <netinet/in.h>
#include <poll.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include <sys/socket.h>
#include <time.h>
#include <unistd.h>

enum {
    DNS_NOT_OURS = -1,  /* no reply to this question: go on waiting */
    DNS_BROKEN = -2,    /* ours, but it cannot be read */
    DNS_TRUNCATED = -3, /* the server says that not everything fit */
    DNS_REFUSED = -4,   /* the server answers with an error */
};

enum { HEADER = 12, LONGEST_PART = 63, LONGEST_NAME = 253, TYPE_A = 1, CLASS_IN = 1 };

static uint16_t get16(const unsigned char *p)
{
    return (uint16_t)(p[0] << 8 | p[1]);
}

static unsigned char *put16(unsigned char *p, uint16_t n)
{
    p[0] = n >> 8;
    p[1] = n & 0xff;
    return p + 2;
}

/* Writes the question for the IPv4 addresses of a name. Returns its size, or 0. */
size_t dns_question(uint16_t id, const char *name, unsigned char *to, size_t room)
{
    size_t length = strlen(name), size = HEADER + length + 2 + 4;
    if (length == 0 || length > LONGEST_NAME || size > room)
        return 0;
    for (const char *part = name;; part += strcspn(part, ".") + 1) {
        size_t n = strcspn(part, ".");
        if (n == 0 || n > LONGEST_PART)
            return 0;
        if (part[n] == '\0')
            break;
    }
    unsigned char *p = put16(to, id);
    p = put16(p, 0x0100); /* recursion desired */
    p = put16(p, 1);      /* questions */
    memset(p, 0, 6);      /* answers and the rest */
    p += 6;
    for (const char *part = name;; part += *(p - 1) == 0 ? 0 : 1) {
        size_t n = strcspn(part, ".");
        *p++ = (unsigned char)n;
        memcpy(p, part, n);
        p += n;
        part += n;
        if (*part == '\0')
            break;
    }
    *p++ = 0;
    p = put16(p, TYPE_A);
    put16(p, CLASS_IN);
    return size;
}

/* Reads the name at *at, which moves behind it. Writes it with dots to `name`. */
static bool read_name(const unsigned char *reply, size_t size, size_t *at, char name[LONGEST_NAME + 2])
{
    size_t from = *at, length = 0;
    bool jumped = false;
    /* Each step brings at least one byte of the name, or jumps. A name that is longer than any has a loop. */
    for (int steps = 0; steps < 2 * LONGEST_NAME; steps++) {
        if (from >= size)
            return false;
        unsigned n = reply[from++];
        if (n >= 0xc0) {
            if (from >= size)
                return false;
            if (!jumped)
                *at = from + 1;
            jumped = true;
            from = (n & 0x3f) << 8 | reply[from];
            continue;
        }
        if (n > LONGEST_PART)
            return false;
        if (n == 0) {
            if (!jumped)
                *at = from;
            name[length ? length - 1 : 0] = '\0'; /* in place of the last dot */
            return true;
        }
        if (n > size - from || length + n + 1 > LONGEST_NAME + 1)
            return false;
        memcpy(name + length, reply + from, n);
        length += n;
        name[length++] = '.';
        from += n;
    }
    return false;
}

/* Reads the reply to the question with this id and name.
   Returns how many addresses it holds and stores the first `room`, or says what is wrong. */
int dns_addresses(const unsigned char *reply, size_t size, uint16_t id, const char *name,
                  struct in_addr *to, int room)
{
    char found[LONGEST_NAME + 2];
    size_t at = HEADER;
    if (size < HEADER || get16(reply) != id || !(reply[2] & 0x80) || get16(reply + 4) != 1)
        return DNS_NOT_OURS;
    if (!read_name(reply, size, &at, found) || size - at < 4 || strcasecmp(found, name) != 0 ||
        get16(reply + at) != TYPE_A || get16(reply + at + 2) != CLASS_IN)
        return DNS_NOT_OURS;
    at += 4;
    if (reply[2] & 0x02)
        return DNS_TRUNCATED;
    if (reply[3] & 0x0f)
        return DNS_REFUSED;
    int count = 0;
    for (int left = get16(reply + 6); left > 0; left--) {
        /* A name, then type, class, how long it is valid, and the length of what follows. */
        if (!read_name(reply, size, &at, found) || size - at < 10)
            return DNS_BROKEN;
        uint16_t type = get16(reply + at), class = get16(reply + at + 2), length = get16(reply + at + 8);
        at += 10;
        if (length > size - at)
            return DNS_BROKEN;
        if (type == TYPE_A && class == CLASS_IN) {
            if (length != 4)
                return DNS_BROKEN;
            if (count < room)
                memcpy(&to[count], reply + at, 4);
            count++;
        }
        at += length;
    }
    return count;
}

/* ── The program ─────────────────────────────────────────────────────────── */

static int cannot(const char *what)
{
    fprintf(stderr, "dns: %s: %s\n", what, strerror(errno));
    return 1;
}

static long long now(void)
{
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec * 1000LL + t.tv_nsec / 1000000;
}

int main(int argc, char **argv)
{
    if (argc != 4) {
        fprintf(stderr, "usage: dns address port name\n");
        return 2;
    }
    const char *name = argv[3];
    struct sockaddr_in server = { .sin_family = AF_INET, .sin_port = htons(atoi(argv[2])) };
    if (inet_pton(AF_INET, argv[1], &server.sin_addr) != 1) {
        fprintf(stderr, "dns: %s is not an IPv4 address\n", argv[1]);
        return 1;
    }
    struct timespec t;
    clock_gettime(CLOCK_REALTIME, &t);
    uint16_t id = (uint16_t)(t.tv_nsec >> 4 ^ getpid());
    unsigned char question[512], reply[4096];
    size_t size = dns_question(id, name, question, sizeof question);
    if (size == 0) {
        fprintf(stderr, "dns: %s is not a name\n", name);
        return 1;
    }
    int fd = socket(AF_INET, SOCK_DGRAM, 0);
    /* Once it is connected, the socket hears nobody but the server. */
    if (fd < 0 || connect(fd, (struct sockaddr *)&server, sizeof server) < 0 || send(fd, question, size, 0) < 0)
        return cannot(argv[1]);
    long long end = now() + 1000;
    for (long long left; (left = end - now()) > 0;) {
        struct pollfd p = { .fd = fd, .events = POLLIN };
        if (poll(&p, 1, left) <= 0)
            continue;
        ssize_t n = recv(fd, reply, sizeof reply, 0);
        if (n < 0)
            return cannot(argv[1]);
        struct in_addr addresses[64];
        int count = dns_addresses(reply, n, id, name, addresses, 64);
        if (count == DNS_NOT_OURS)
            continue;
        for (int i = 0; i < count && i < 64; i++)
            puts(inet_ntoa(addresses[i]));
        if (count > 0)
            return 0;
        const char *why[] = { "has no address", "", "broken reply", "the reply did not fit", "the server refuses" };
        fprintf(stderr, "dns: %s: %s\n", name, why[-count]);
        return 1;
    }
    fprintf(stderr, "dns: %s: no reply\n", name);
    return 1;
}
