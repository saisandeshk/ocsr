#include <arpa/inet.h>
#include <netinet/in.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <unistd.h>

/* Greets one client on this port of 127.0.0.1. Returns the status for main. */
static int serve(int port)
{
    (void)port;
    return 0;
}

/* Prints everything that the server at this address says. */
static int visit(const char *address, int port)
{
    (void)address, (void)port;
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
