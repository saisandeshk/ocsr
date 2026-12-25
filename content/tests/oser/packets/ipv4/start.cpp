#include <cstddef>
#include <cstdint>
#include <iostream>
#include <optional>
#include <span>
#include <string>
#include <vector>

using address = std::uint32_t; /* 192.0.2.7 is 0xc0000207 */
using bytes = std::span<const std::uint8_t>;

struct packet {
    address source, destination;
    int protocol;        /* what the payload is: 6 is TCP, 17 is UDP */
    bool fragment;       /* only a part of a larger packet */
    bytes payload;       /* in the bytes that were given to decode */
    std::size_t missing; /* how many of its bytes were not captured */
};

/* The packet that these captured bytes begin with, or nothing when it has no valid header. */
std::optional<packet> decode(bytes captured)
{
    (void)captured;
    return {};
}

struct route {
    address network;
    int length;         /* how many leading bits have to match: 0 to 32 */
    address gateway;    /* 0: the network is right at the interface */
    std::string device; /* the interface */
};

struct hop {
    address next; /* whose hardware address is needed */
    std::string device;
};

/* Where a packet to this address goes next, or nothing when no route matches. */
std::optional<hop> next_hop(std::span<const route> routes, address to)
{
    (void)routes, (void)to;
    return {};
}

int main()
{
    const std::vector<route> routes{
        { 0x00000000, 0, 0xc6336401, "eth0" },
        { 0xc0000200, 24, 0, "eth1" },
    };
    auto to = next_hop(routes, 0xc0000207);
    std::cout << (to ? to->device : "no route") << '\n';
}
