#include <arpa/inet.h>
#include <errno.h>
#include <fcntl.h>
#include <netinet/in.h>
#include <poll.h>
#include <signal.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <unistd.h>

/* What the server knows about one client. */
struct client {
    int fd;
    /* its decoder, and its replies that are not sent yet */
};

int main(int argc, char **argv)
{
    if (argc != 2) {
        fprintf(stderr, "usage: multiplexing port\n");
        return 2;
    }
    (void)argv;
    /* Listen, and let poll say which client can go on. */
    return 0;
}
