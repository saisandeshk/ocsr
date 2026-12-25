#include <arpa/inet.h>
#include <errno.h>
#include <fcntl.h>
#include <netdb.h>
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
    fprintf(stderr, "half-close: %s: %s\n", what, strerror(errno));
    return 1;
}

/* read, begun again after an interruption. */
static ssize_t read_some(int fd, char *bytes, size_t n)
{
    ssize_t got;
    do
        got = read(fd, bytes, n);
    while (got < 0 && errno == EINTR);
    return got;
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

/* Copies until the end of `from`. Returns how many bytes there were, or -1. */
static long long copy(int from, int to)
{
    char buffer[16384];
    long long all = 0;
    ssize_t n;
    while ((n = read_some(from, buffer, sizeof buffer)) > 0) {
        if (!write_all(to, buffer, n))
            return -1;
        all += n;
    }
    return n < 0 ? -1 : all;
}

/* Counts what the client sends until it closes its side, and tells it. */
static bool answer(int client)
{
    char buffer[16384], text[64];
    unsigned long long all = 0;
    ssize_t n;
    while ((n = read_some(client, buffer, sizeof buffer)) > 0)
        all += n;
    if (n < 0)
        return false;
    int length = snprintf(text, sizeof text, "received %llu\n", all);
    return write_all(client, text, length);
}

/* Tells each client in turn how many bytes it has sent. */
static int receive(const char *port)
{
    int listener = socket(AF_INET, SOCK_STREAM, 0), on = 1;
    if (listener < 0)
        return cannot("socket");
    setsockopt(listener, SOL_SOCKET, SO_REUSEADDR, &on, sizeof on);
    struct sockaddr_in here = {
        .sin_family = AF_INET,
        .sin_port = htons(atoi(port)),
        .sin_addr.s_addr = htonl(INADDR_LOOPBACK),
    };
    if (bind(listener, (struct sockaddr *)&here, sizeof here) < 0 || listen(listener, 16) < 0)
        return cannot(port);
    for (;;) {
        int client = accept(listener, NULL, NULL);
        if (client < 0) {
            if (errno == EINTR || errno == ECONNABORTED)
                continue;
            return cannot("accept");
        }
        if (!answer(client))
            cannot("client");
        close(client);
    }
}

/* Connects to the first address of this name that answers. Returns -1 when none does. */
static int reach(const char *host, const char *port)
{
    struct addrinfo wanted = { .ai_socktype = SOCK_STREAM }, *all;
    int wrong = getaddrinfo(host, port, &wanted, &all), fd = -1;
    if (wrong) {
        fprintf(stderr, "half-close: %s: %s\n", host, gai_strerror(wrong));
        return -1;
    }
    for (struct addrinfo *a = all; a && a == all; a = a->ai_next) {
        fd = socket(a->ai_family, a->ai_socktype, a->ai_protocol);
        if (fd >= 0 && connect(fd, a->ai_addr, a->ai_addrlen) < 0) {
            int why = errno;
            close(fd);
            errno = why;
            fd = -1;
        }
    }
    if (fd < 0)
        cannot(host);
    freeaddrinfo(all);
    return fd;
}

/* Sends a file, and prints the answer. */
static int upload(const char *host, const char *port, const char *path)
{
    int file = open(path, O_RDONLY);
    if (file < 0)
        return cannot(path);
    int line = reach(host, port);
    if (line < 0)
        return 1;
    if (copy(file, line) < 0)
        return cannot("sending the file");
    /* The receiver sees the end of the file now, and can still answer. */
    if (shutdown(line, SHUT_WR) < 0)
        return cannot("shutdown");
    long long said = copy(line, STDOUT_FILENO);
    if (said < 0)
        return cannot("reading the answer");
    if (said == 0) {
        fprintf(stderr, "half-close: the receiver said nothing\n");
        return 1;
    }
    close(line);
    close(file);
    return 0;
}

int main(int argc, char **argv)
{
    signal(SIGPIPE, SIG_IGN);
    if (argc == 3 && strcmp(argv[1], "receiver") == 0)
        return receive(argv[2]);
    if (argc == 5 && strcmp(argv[1], "sender") == 0)
        return upload(argv[2], argv[3], argv[4]);
    fprintf(stderr, "usage: half-close receiver port | half-close sender host port file\n");
    return 2;
}
