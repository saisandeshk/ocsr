#include <cstdint>
#include <iostream>
#include <optional>
#include <span>
#include <vector>

using Bytes = std::span<const std::uint8_t>;

struct Ipv4 {
    int protocol, ttl;
    std::uint32_t from, to;
    bool fragment; /* only a part of a larger packet */
    Bytes data;    /* what the packet carries behind its header */
};

/* The packet at the start of these bytes, or nothing when it is not whole and valid. */
std::optional<Ipv4> read_ipv4(Bytes captured)
{
    (void)captured;
    return std::nullopt;
}

struct Route {
    std::uint32_t network;
    int bits;              /* 0 to 32: how many leading bits must match */
    std::uint32_t gateway; /* 0 when the network is right here */
};

/* Who gets a packet for this destination next: a gateway, or the destination itself.
   Nothing when no route matches. */
std::optional<std::uint32_t> next_hop(const std::vector<Route> &routes, std::uint32_t destination)
{
    (void)routes, (void)destination;
    return std::nullopt;
}

int main(int argc, char **argv)
{
    if (argc != 2) {
        std::cerr << "usage: ipv4 routes\n";
        return 2;
    }
    (void)argv;
    /* Read the routes and the bytes of a packet, and print where it goes next. */
    return 0;
}
