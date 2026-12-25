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

enum { HEADER = 9, LONGEST = 1000, ATTEMPTS = 4, FIRST_WAIT = 100 };

/* Prints each message once and acknowledges it. */
static int receive_all(int port)
{
    (void)port;
    return 0;
}

/* Sends the words as messages, each until it is acknowledged. */
static int send_all(const char *address, int port, char **words)
{
    (void)address, (void)port, (void)words;
    return 0;
}

int main(int argc, char **argv)
{
    if (argc == 3 && strcmp(argv[1], "receiver") == 0)
        return receive_all(atoi(argv[2]));
    if (argc > 4 && strcmp(argv[1], "sender") == 0)
        return send_all(argv[2], atoi(argv[3]), argv + 4);
    fprintf(stderr, "usage: reliable receiver port | reliable sender address port word...\n");
    return 2;
}
