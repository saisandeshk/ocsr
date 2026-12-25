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

enum { HEADER = 9, LONGEST = 1000, ATTEMPTS = 4, FIRST_WAIT = 100 };

static int cannot(const char *what)
{
    fprintf(stderr, "reliable: %s: %s\n", what, strerror(errno));
    return 1;
}

static long long now(void)
{
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec * 1000LL + t.tv_nsec / 1000000;
}

static void write_header(unsigned char *to, char kind, uint32_t session, uint32_t number)
{
    session = htonl(session);
    number = htonl(number);
    to[0] = kind;
    memcpy(to + 1, &session, 4);
    memcpy(to + 5, &number, 4);
}

/* Returns the kind of the datagram, or 0 when it is too short for one of ours. */
static char read_header(const unsigned char *from, ssize_t size, uint32_t *session, uint32_t *number)
{
    if (size < HEADER)
        return 0;
    memcpy(session, from + 1, 4);
    memcpy(number, from + 5, 4);
    *session = ntohl(*session);
    *number = ntohl(*number);
    return from[0];
}

/* ── The receiver ────────────────────────────────────────────────────────── */

/* Prints each message once and acknowledges it. */
static int receive_all(int port)
{
    int fd = socket(AF_INET, SOCK_DGRAM, 0);
    struct sockaddr_in here = {
        .sin_family = AF_INET,
        .sin_port = htons(port),
        .sin_addr.s_addr = htonl(INADDR_LOOPBACK),
    };
    if (fd < 0 || bind(fd, (struct sockaddr *)&here, sizeof here) < 0)
        return cannot("waiting on this port");
    uint32_t session = 0, had = 0; /* the messages of this session until `had` are printed */
    for (;;) {
        unsigned char data[HEADER + LONGEST];
        struct sockaddr_in from;
        socklen_t length = sizeof from;
        uint32_t of, number;
        ssize_t size = recvfrom(fd, data, sizeof data, 0, (struct sockaddr *)&from, &length);
        if (read_header(data, size, &of, &number) != 'D' || number == 0)
            continue;
        if (number == 1 && (of != session || had == 0)) {
            session = of;
            had = 0;
        }
        if (of != session || number > had + 1)
            continue;
        if (number == had + 1) {
            fwrite(data + HEADER, 1, size - HEADER, stdout);
            putchar('\n');
            fflush(stdout);
            had = number;
        }
        /* Also for one that we had: our reply to it may be what was lost. */
        write_header(data, 'A', of, number);
        sendto(fd, data, HEADER, 0, (struct sockaddr *)&from, length);
    }
}

/* ── The sender ──────────────────────────────────────────────────────────── */

/* Whether the acknowledgement of this message comes within some milliseconds. */
static bool acknowledged(int fd, uint32_t session, uint32_t number, int wait)
{
    long long end = now() + wait;
    for (long long left; (left = end - now()) > 0;) {
        struct pollfd p = { .fd = fd, .events = POLLIN };
        if (poll(&p, 1, left) <= 0)
            continue;
        unsigned char data[HEADER + LONGEST];
        uint32_t of, which;
        ssize_t size = recv(fd, data, sizeof data, 0);
        if (read_header(data, size, &of, &which) == 'A' && of == session && which == number)
            return true;
    }
    return false;
}

/* Sends the words as messages, each until it is acknowledged. */
static int send_all(const char *address, int port, char **words)
{
    struct sockaddr_in to = { .sin_family = AF_INET, .sin_port = htons(port) };
    if (inet_pton(AF_INET, address, &to.sin_addr) != 1) {
        fprintf(stderr, "reliable: %s is not an IPv4 address\n", address);
        return 1;
    }
    int fd = socket(AF_INET, SOCK_DGRAM, 0);
    /* Once it is connected, the socket hears nobody but the receiver. */
    if (fd < 0 || connect(fd, (struct sockaddr *)&to, sizeof to) < 0)
        return cannot(address);
    uint32_t session;
    if (getrandom(&session, sizeof session, 0) != sizeof session)
        return cannot("choosing a session");
    for (uint32_t number = 1; words[number - 1]; number++) {
        const char *text = words[number - 1];
        size_t size = strlen(text);
        if (size > LONGEST) {
            fprintf(stderr, "reliable: message %u is too long\n", number);
            return 1;
        }
        unsigned char data[HEADER + LONGEST];
        write_header(data, 'D', session, number);
        memcpy(data + HEADER, text, size);
        int attempt = 0;
        do {
            if (attempt == ATTEMPTS) {
                fprintf(stderr, "reliable: message %u is not acknowledged\n", number);
                return 1;
            }
            /* What cannot be sent now, because nobody is there yet, is like one that was lost. */
            send(fd, data, HEADER + size, 0);
            attempt++;
        } while (!acknowledged(fd, session, number, FIRST_WAIT));
    }
    close(fd);
    return 0;
}

int main(int argc, char **argv)
{
    if (argc == 3 && strcmp(argv[1], "receiver") == 0)
        return receive_all(atoi(argv[2]));
    if (argc > 4 && strcmp(argv[1], "sender") == 0)
        return send_all(argv[2], atoi(argv[3]), argv + 4);
    fprintf(stderr, "usage: reliable receiver port | reliable sender address port word...\n");
    return 2;
}
