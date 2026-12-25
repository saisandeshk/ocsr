#include <arpa/inet.h>
#include <errno.h>
#include <netinet/in.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <unistd.h>

enum {
    DNS_NOT_OURS = -1,  /* no reply to this question: go on waiting */
    DNS_BROKEN = -2,    /* ours, but it cannot be read */
    DNS_TRUNCATED = -3, /* the server says that not everything fit */
    DNS_REFUSED = -4,   /* the server answers with an error */
};

/* Writes the question for the IPv4 addresses of a name. Returns its size, or 0. */
size_t dns_question(uint16_t id, const char *name, unsigned char *to, size_t room)
{
    (void)id, (void)name, (void)to, (void)room;
    return 0;
}

/* Reads the reply to the question with this id and name.
   Returns how many addresses it holds and stores the first `room`, or says what is wrong. */
int dns_addresses(const unsigned char *reply, size_t size, uint16_t id, const char *name,
                  struct in_addr *to, int room)
{
    (void)reply, (void)size, (void)id, (void)name, (void)to, (void)room;
    return DNS_NOT_OURS;
}

int main(int argc, char **argv)
{
    if (argc != 4) {
        fprintf(stderr, "usage: dns address port name\n");
        return 2;
    }
    (void)argv;
    /* Send the question to the server, and print the addresses of the reply that is ours. */
    return 0;
}
