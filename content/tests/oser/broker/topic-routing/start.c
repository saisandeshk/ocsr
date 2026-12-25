#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <signal.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/un.h>
#include <unistd.h>

enum { LONGEST = 1024, LONGEST_TOPIC = 64, QUEUE = 64 };

/* What the broker shares with everyone who wants to know. */
struct counters {
    uint64_t published, delivered, dropped;
};

/* Routes messages until SIGTERM. Returns the exit status. */
static int serve(const char *path, const char *name)
{
    (void)path, (void)name;
    return 0;
}

/* Prints the counters. Returns the exit status. */
static int status(const char *name)
{
    (void)name;
    return 0;
}

int main(int argc, char **argv)
{
    if (argc == 4 && strcmp(argv[1], "serve") == 0)
        return serve(argv[2], argv[3]);
    if (argc == 3 && strcmp(argv[1], "status") == 0)
        return status(argv[2]);
    fprintf(stderr, "usage: topic-routing serve path counters | topic-routing status counters\n");
    return 2;
}
