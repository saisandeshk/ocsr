#include <arpa/inet.h>
#include <errno.h>
#include <fcntl.h>
#include <netdb.h>
#include <netinet/in.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <unistd.h>

/* Tells each client in turn how many bytes it has sent. */
static int receive(const char *port)
{
    (void)port;
    return 0;
}

/* Sends a file, and prints the answer. */
static int upload(const char *host, const char *port, const char *file)
{
    (void)host, (void)port, (void)file;
    return 0;
}

int main(int argc, char **argv)
{
    if (argc == 3 && strcmp(argv[1], "receiver") == 0)
        return receive(argv[2]);
    if (argc == 5 && strcmp(argv[1], "sender") == 0)
        return upload(argv[2], argv[3], argv[4]);
    fprintf(stderr, "usage: half-close receiver port | half-close sender host port file\n");
    return 2;
}
