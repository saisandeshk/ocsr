#include <arpa/inet.h>
#include <errno.h>
#include <netinet/in.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <unistd.h>

static int cannot(const char *what)
{
    fprintf(stderr, "loopback: %s: %s\n", what, strerror(errno));
    return 1;
}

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

/* Greets one client on this port of 127.0.0.1. Returns the status for main. */
static int serve(int port)
{
    int listener = socket(AF_INET, SOCK_STREAM, 0), on = 1;
    if (listener < 0)
        return cannot("socket");
    /* The connection of the last run may still linger on this port. */
    setsockopt(listener, SOL_SOCKET, SO_REUSEADDR, &on, sizeof on);
    struct sockaddr_in here = {
        .sin_family = AF_INET,
        .sin_port = htons(port),
        .sin_addr.s_addr = htonl(INADDR_LOOPBACK),
    };
    if (bind(listener, (struct sockaddr *)&here, sizeof here) < 0 || listen(listener, 1) < 0)
        return cannot("listen");
    int client = accept(listener, NULL, NULL);
    if (client < 0)
        return cannot("accept");
    if (!write_all(client, "hello\n", 6))
        return cannot("write");
    close(client);
    close(listener);
    return 0;
}

/* Prints everything that the server at this address says. */
static int visit(const char *address, int port)
{
    struct sockaddr_in there = { .sin_family = AF_INET, .sin_port = htons(port) };
    if (inet_pton(AF_INET, address, &there.sin_addr) != 1) {
        fprintf(stderr, "loopback: %s is not an IPv4 address\n", address);
        return 1;
    }
    int fd = socket(AF_INET, SOCK_STREAM, 0);
    if (fd < 0)
        return cannot("socket");
    if (connect(fd, (struct sockaddr *)&there, sizeof there) < 0)
        return cannot(address);
    char buffer[4096];
    ssize_t n;
    while ((n = read(fd, buffer, sizeof buffer)) != 0) {
        if (n < 0 && errno == EINTR)
            continue;
        if (n < 0)
            return cannot("read");
        if (!write_all(STDOUT_FILENO, buffer, n))
            return cannot("write");
    }
    close(fd);
    return 0;
}

int main(int argc, char **argv)
{
    if (argc == 3 && strcmp(argv[1], "server") == 0)
        return serve(atoi(argv[2]));
    if (argc == 4 && strcmp(argv[1], "client") == 0)
        return visit(argv[2], atoi(argv[3]));
    fprintf(stderr, "usage: loopback server port | loopback client address port\n");
    return 2;
}
