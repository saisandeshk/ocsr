The tests use these types and call this function. What `Flows` has inside is up to you.

```cpp
using Bytes = std::span<const std::uint8_t>;

struct Transport {
    enum Kind {
        Tcp,     /* protocol 6 */
        Udp,     /* protocol 17 */
        Unknown, /* any other protocol */
        Broken   /* TCP or UDP, but not whole or with impossible lengths */
    } kind;
    std::uint16_t from, to; /* the ports, when it is TCP or UDP */
    Bytes data;             /* and what the application sent */
};

/* Looks at what an IPv4 packet with this protocol number carries. */
Transport read_transport(int protocol, Bytes packet);

struct Endpoint {
    std::uint32_t address;
    std::uint16_t port;
};
struct Place {
    std::size_t flow; /* 0 for the first conversation, then 1, 2, ... */
    bool back;        /* against the direction of its first packet */
};

class Flows {
public:
    /* Finds the conversation of a packet, or begins one. */
    Place add(int protocol, Endpoint from, Endpoint to);
};
```

- `packet` is everything behind the IPv4 header. There may be more bytes than UDP says it has: these are no data.
- The conversations are numbered in the order in which they begin.
- A hundred thousand packets of fifty thousand conversations take at most two seconds.

What your program prints is up to you.
