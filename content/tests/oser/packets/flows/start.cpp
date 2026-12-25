#include <cstddef>
#include <cstdint>
#include <iostream>
#include <span>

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
Transport read_transport(int protocol, Bytes packet)
{
    (void)protocol, (void)packet;
    return {Transport::Broken, 0, 0, {}};
}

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
    Place add(int protocol, Endpoint from, Endpoint to)
    {
        (void)protocol, (void)from, (void)to;
        return {0, false};
    }
};

int main()
{
    // A request from port 51000 to port 80, and its reply: one conversation, two directions.
}
