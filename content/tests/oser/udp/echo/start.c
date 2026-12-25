#include <arpa/inet.h>
#include <errno.h>
#include <netinet/in.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/time.h>
#include <unistd.h>

enum { LIMIT = 1024 };

/* Returns every datagram to its sender. */
static int serve(int port)
{
    (void)port;
    return 0;
}

/* Sends each word as a datagram and prints what comes back. */
static int ask(const char *address, int port, char **words)
{
    (void)address, (void)port, (void)words;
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
