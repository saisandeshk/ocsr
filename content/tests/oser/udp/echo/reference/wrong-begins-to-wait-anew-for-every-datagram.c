#include <arpa/inet.h>
#include <errno.h>
#include <netinet/in.h>
#include <poll.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <time.h>
#include <unistd.h>

enum { LIMIT = 1024, PATIENCE = 500 };

static int cannot(const char *what)
{
    fprintf(stderr, "echo: %s: %s\n", what, strerror(errno));
    return 1;
}

static long long now(void)
{
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec * 1000LL + t.tv_nsec / 1000000;
}

/* Returns every datagram to its sender. */
static int serve(int port)
{
    int fd = socket(AF_INET, SOCK_DGRAM, 0);
    struct sockaddr_in here = {
        .sin_family = AF_INET,
        .sin_port = htons(port),
        .sin_addr.s_addr = htonl(INADDR_LOOPBACK),
    };
    if (fd < 0 || bind(fd, (struct sockaddr *)&here, sizeof here) < 0)
        return cannot("waiting on this port");
    for (;;) {
        char data[LIMIT + 1], address[INET_ADDRSTRLEN]; /* one byte more tells that it was too long */
        struct sockaddr_in from;
        socklen_t size = sizeof from;
        ssize_t n = recvfrom(fd, data, sizeof data, 0, (struct sockaddr *)&from, &size);
        if (n < 0) {
            cannot("receive");
            continue;
        }
        inet_ntop(AF_INET, &from.sin_addr, address, sizeof address);
        printf("%s:%d ", address, ntohs(from.sin_port));
        if (n > LIMIT)
            printf("too long\n");
        else
            printf("%zd\n", n);
        fflush(stdout);
        if (n <= LIMIT && sendto(fd, data, n, 0, (struct sockaddr *)&from, size) < 0)
            cannot("send");
    }
}

/* Waits for a datagram from this server and nobody else. Returns its size, or -1 when none comes in time. */
static ssize_t receive(int fd, const struct sockaddr_in *server, char *data, size_t room)
{
    long long end = now() + PATIENCE;
    for (long long left; (left = end - now()) > 0;) {
        struct pollfd p = { .fd = fd, .events = POLLIN };
        if (poll(&p, 1, left) <= 0)
            continue;
        end = now() + PATIENCE;
        struct sockaddr_in from;
        socklen_t size = sizeof from;
        ssize_t n = recvfrom(fd, data, room, 0, (struct sockaddr *)&from, &size);
        if (n >= 0 && from.sin_port == server->sin_port && from.sin_addr.s_addr == server->sin_addr.s_addr)
            return n;
    }
    return -1;
}

/* Sends each word as a datagram and prints what comes back. */
static int ask(const char *address, int port, char **words)
{
    struct sockaddr_in server = { .sin_family = AF_INET, .sin_port = htons(port) };
    if (inet_pton(AF_INET, address, &server.sin_addr) != 1) {
        fprintf(stderr, "echo: %s is not an IPv4 address\n", address);
        return 1;
    }
    int fd = socket(AF_INET, SOCK_DGRAM, 0);
    if (fd < 0)
        return cannot("socket");
    for (; *words; words++) {
        char data[LIMIT];
        if (sendto(fd, *words, strlen(*words), 0, (struct sockaddr *)&server, sizeof server) < 0)
            return cannot("send");
        ssize_t n = receive(fd, &server, data, sizeof data);
        if (n < 0) {
            fprintf(stderr, "echo: no reply\n");
            return 1;
        }
        fwrite(data, 1, n, stdout);
        putchar('\n');
    }
    close(fd);
    return 0;
}

int main(int argc, char **argv)
{
    if (argc == 3 && strcmp(argv[1], "server") == 0)
        return serve(atoi(argv[2]));
    if (argc > 4 && strcmp(argv[1], "client") == 0)
        return ask(argv[2], atoi(argv[3]), argv + 4);
    fprintf(stderr, "usage: echo server port | echo client address port word...\n");
    return 2;
}
