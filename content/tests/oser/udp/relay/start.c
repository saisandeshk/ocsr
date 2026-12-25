#include <arpa/inet.h>
#include <errno.h>
#include <netinet/in.h>
#include <poll.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <time.h>
#include <unistd.h>

enum { LARGEST = 2048, WAITING = 64, INSTRUCTIONS = 200 };

int main(int argc, char **argv)
{
    if (argc < 3) {
        fprintf(stderr, "usage: relay port to-port [instruction]...\n");
        return 2;
    }
    int port = atoi(argv[1]), to = atoi(argv[2]);
    (void)port, (void)to;
    /* Read the instructions, then pass on what comes, as they say. */
    return 0;
}
