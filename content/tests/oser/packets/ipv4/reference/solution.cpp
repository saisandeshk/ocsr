#include <algorithm>
#include <cstddef>
#include <cstdint>
#include <format>
#include <iostream>
#include <optional>
#include <span>
#include <string>
#include <vector>

using address = std::uint32_t; /* 192.0.2.7 is 0xc0000207 */
using bytes = std::span<const std::uint8_t>;

/* The number in these few bytes. The protocols send the high byte first. */
static std::uint32_t big(bytes from)
{
    std::uint32_t n = 0;
    for (std::uint8_t byte : from)
        n = n << 8 | byte;
    return n;
}

struct packet {
    address source, destination;
    int protocol;        /* what the payload is: 6 is TCP, 17 is UDP */
    bool fragment;       /* only a part of a larger packet */
    bytes payload;       /* in the bytes that were given to decode */
    std::size_t missing; /* how many bytes of the payload were not captured */
};

/* The sum of the 16-bit words, with each carry added at the low end. With its checksum a good header gives 0xffff. */
static std::uint32_t ones_sum(bytes header)
{
    std::uint32_t sum = 0;
    for (std::size_t i = 0; i < header.size(); i += 2)
        sum += big(header.subspan(i, 2));
    while (sum > 0xffff)
        sum = (sum & 0xffff) + (sum >> 16);
    return sum;
}

/* The packet that these captured bytes begin with, or nothing when it has no valid header. */
std::optional<packet> decode(bytes captured)
{
    if (captured.size() < 20 || captured[0] >> 4 != 4)
        return {};
    const std::size_t header = std::size_t(captured[0] & 0xf) * 4, total = big(captured.subspan(2, 2));
    if (header < 20 || header > captured.size() || header > total || ones_sum(captured.first(header)) != 0xffff)
        return {};
    const std::size_t end = std::min(total, captured.size()); /* behind the packet a frame can have a filling */
    return packet{ .source = big(captured.subspan(12, 4)),
                   .destination = big(captured.subspan(16, 4)),
                   .protocol = captured[9],
                   .fragment = (big(captured.subspan(6, 2)) & 0x3fff) != 0, /* "more follow" or a place behind the first */
                   .payload = captured.subspan(header, end - header),
                   .missing = total - end };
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
    const route *best = nullptr;
    for (const route &r : routes) {
        const address mask = r.length ? ~address{ 0 } << (32 - r.length) : 0; /* a shift by 32 is not defined */
        if ((to & mask) == r.network && (!best || r.length > best->length))
            best = &r;
    }
    if (!best)
        return {};
    return hop{ best->gateway ? best->gateway : to, best->device };
}

static std::string ip(std::uint32_t address)
{
    return std::format("{}.{}.{}.{}", address >> 24, address >> 16 & 0xff, address >> 8 & 0xff, address & 0xff);
}

int main()
{
    const std::vector<route> routes{
        { 0x00000000, 0, 0xc6336401, "eth0" },
        { 0xc0000200, 24, 0, "eth1" },
    };
    const std::uint8_t captured[] = { 0x45, 0x00, 0x00, 0x14, 0x00, 0x07, 0x40, 0x00, 0x40, 0x06,
                                      0xb6, 0xdf, 0xc0, 0x00, 0x02, 0x01, 0xc0, 0x00, 0x02, 0x07 };
    const auto found = decode(captured);
    if (!found) {
        std::cout << "not a valid header\n";
        return 1;
    }
    const auto way = next_hop(routes, found->destination);
    std::cout << ip(found->source) << " to " << ip(found->destination) << ": "
              << (way ? "next is " + ip(way->next) + " at " + way->device : "no route") << '\n';
}
