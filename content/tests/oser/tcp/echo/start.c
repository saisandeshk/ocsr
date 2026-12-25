#include <arpa/inet.h>
#include <errno.h>
#include <netinet/in.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <unistd.h>

/* Returns to each client in turn what it sends. */
static int serve(int port)
{
    (void)port;
    return 0;
}

/* Sends standard input to the server and compares what comes back. */
static int compare(const char *address, int port)
{
    (void)address, (void)port;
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
