#include <arpa/inet.h>
#include <errno.h>
#include <netinet/in.h>
#include <signal.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <unistd.h>

static int cannot(const char *what)
{
    fprintf(stderr, "echo: %s: %s\n", what, strerror(errno));
    return 1;
}

/* Writes all n bytes, in as many calls as it takes. */
static bool write_all(int fd, const char *bytes, size_t n)
{
    while (n > 0) {
        ssize_t written = write(fd, bytes, n);
        if (written < 0 && errno == EINTR)
            continue;
        if (written < 0)
            return false;
        bytes += written;
        n -= written;
    }
    return true;
}

/* Reads until there are n bytes or the end. Returns how many there are, or -1. */
static ssize_t read_up_to(int fd, char *bytes, size_t n)
{
    size_t got = 0;
    while (got < n) {
        ssize_t r = read(fd, bytes + got, n - got);
        if (r < 0 && errno == EINTR)
            continue;
        if (r < 0)
            return -1;
        if (r == 0)
            break;
        got += r;
    }
    return got;
}

static void echo(int client)
{
    char buffer[512];
    ssize_t n;
    while ((n = read(client, buffer, sizeof buffer)) != 0) {
        if (n < 0 && errno == EINTR)
            continue;
        if (n < 0 || !write_all(client, buffer, n)) {
            cannot("client");
            return;
        }
    }
}

/* Returns to each client in turn what it sends. */
static int serve(int port)
{
    int listener = socket(AF_INET, SOCK_STREAM, 0), on = 1;
    if (listener < 0)
        return cannot("socket");
    setsockopt(listener, SOL_SOCKET, SO_REUSEADDR, &on, sizeof on);
    struct sockaddr_in here = {
        .sin_family = AF_INET,
        .sin_port = htons(port),
        .sin_addr.s_addr = htonl(INADDR_LOOPBACK),
    };
    if (bind(listener, (struct sockaddr *)&here, sizeof here) < 0 || listen(listener, 16) < 0)
        return cannot("listen");
    /* Writing to a client that is gone is an error like any other, not the end of the server. */
    signal(SIGPIPE, SIG_IGN);
    for (;;) {
        int client = accept(listener, NULL, NULL);
        if (client < 0) {
            if (errno == EINTR || errno == ECONNABORTED)
                continue;
            return cannot("accept");
        }
        echo(client);
        close(client);
    }
}

/* Sends standard input to the server and compares what comes back. */
static int compare(const char *address, int port)
{
    static char sent[4096], returned[4096];
    struct sockaddr_in there = { .sin_family = AF_INET, .sin_port = htons(port) };
    if (inet_pton(AF_INET, address, &there.sin_addr) != 1) {
        fprintf(stderr, "echo: %s is not an IPv4 address\n", address);
        return 1;
    }
    ssize_t n = read_up_to(STDIN_FILENO, sent, sizeof sent);
    if (n < 0)
        return cannot("standard input");
    int fd = socket(AF_INET, SOCK_STREAM, 0);
    if (fd < 0)
        return cannot("socket");
    if (connect(fd, (struct sockaddr *)&there, sizeof there) < 0)
        return cannot(address);
    if (!write_all(fd, sent, n))
        return cannot("write");
    ssize_t got = read_up_to(fd, returned, n);
    if (got < 0)
        return cannot("read");
    if (got < n) {
        fprintf(stderr, "echo: only %zd of %zd bytes came back\n", got, n);
        return 1;
    }
    close(fd);
    puts(strncmp(sent, returned, n) == 0 ? "same" : "different");
    return 0;
}

int main(int argc, char **argv)
{
    if (argc == 3 && strcmp(argv[1], "server") == 0)
        return serve(atoi(argv[2]));
    if (argc == 4 && strcmp(argv[1], "client") == 0)
        return compare(argv[2], atoi(argv[3]));
    fprintf(stderr, "usage: echo server port | echo client address port\n");
    return 2;
}
