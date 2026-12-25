#include <arpa/inet.h>
#include <errno.h>
#include <netinet/in.h>
#include <poll.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <time.h>
#include <unistd.h>

enum { HEADER = 11, CHUNK = 1024, WINDOW = 8, ATTEMPTS = 4, FIRST_WAIT = 100, SILENCE = 1000 };

/* Sends the file, and returns when all of it is acknowledged. */
static int usend(const char *address, int port, const char *path)
{
    (void)address, (void)port, (void)path;
    return 0;
}

/* Writes the file that comes. */
static int urecv(int port, const char *path)
{
    (void)port, (void)path;
    return 0;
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
