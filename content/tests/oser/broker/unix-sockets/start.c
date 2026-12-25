#include <errno.h>
#include <poll.h>
#include <signal.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/un.h>
#include <unistd.h>

enum { LONGEST = 1024 };

/* Prints what the senders say, until SIGTERM. Returns the exit status. */
static int listen_at(const char *path)
{
    (void)path;
    return 0;
}

/* Sends each of these messages by itself. Returns the exit status. */
static int send_to(const char *path, char **messages, int count)
{
    (void)path, (void)messages, (void)count;
    return 0;
}

int main(int argc, char **argv)
{
    if (argc == 3 && strcmp(argv[1], "listen") == 0)
        return listen_at(argv[2]);
    if (argc >= 3 && strcmp(argv[1], "send") == 0)
        return send_to(argv[2], argv + 3, argc - 3);
    fprintf(stderr, "usage: unix-sockets listen path | unix-sockets send path message...\n");
    return 2;
}
