The tests call these functions with questions and replies that are ready as bytes:

```c
/* Writes the question for the IPv4 addresses of a name, as a complete
   message: one question of type A and class IN, recursion desired. Returns
   its size, or 0 when the name is not valid or there is no room for it. */
size_t dns_question(uint16_t id, const char *name,
                    unsigned char *to, size_t room);

enum {
    DNS_NOT_OURS = -1,  /* no reply to this question: go on waiting */
    DNS_BROKEN = -2,    /* ours, but it cannot be read */
    DNS_TRUNCATED = -3, /* the server says that not everything fit */
    DNS_REFUSED = -4,   /* the server answers with an error */
};

/* Reads the reply to the question with this id and name. Returns how many
   addresses its answers hold and stores the first `room`, or says which of
   the above it is. */
int dns_addresses(const unsigned char *reply, size_t size,
                  uint16_t id, const char *name,
                  struct in_addr *to, int room);
```

- A name is valid when each part between the dots has 1 to 63 bytes and the whole has at most 253.
- A reply is ours when it is marked as a reply, has our id and repeats our question. Capital and small letters are the same in a name. Everything shorter than a header is not ours.
- Answers of other types, such as an alias (CNAME), are skipped. In the tests the addresses always belong to the name asked for, or to its alias.
- Names may be compressed. The reply is broken when a name never ends or something in it lies outside of the message.
- The reply can lie at any address, also an odd one, and nothing behind its `size` bytes may be read.

They also run your program as `dns <address> <port> <name>`. It sends the question to this server over UDP and prints each address on a line of its own. It waits one second for a reply that is ours from this server, and ignores everything else. When there is none, or the reply brings no address, it says so on standard error and ends with status 1.
