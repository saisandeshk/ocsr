#include <algorithm>
#include <cstddef>
#include <cstdint>
#include <iostream>
#include <map>
#include <span>
#include <tuple>
#include <utility>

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

static std::uint16_t big16(Bytes from, std::size_t at)
{
    return static_cast<std::uint16_t>(from[at] << 8 | from[at + 1]);
}

Transport read_transport(int protocol, Bytes packet)
{
    constexpr int tcp = 6, udp = 17;
    constexpr std::size_t udp_header = 8, shortest_tcp_header = 20;
    const Transport broken{Transport::Broken, 0, 0, {}};

    if (protocol == udp) {
        if (packet.size() < udp_header)
            return broken;
        std::size_t length = big16(packet, 4); // of header and data together
        if (length < udp_header || length > packet.size())
            return broken;
        return {Transport::Udp, big16(packet, 0), big16(packet, 2), packet.subspan(udp_header, length - udp_header)};
    }
    if (protocol == tcp) {
        if (packet.size() < shortest_tcp_header)
            return broken;
        std::size_t header = (packet[12] >> 4) * std::size_t{4}; // options included
        if (header < shortest_tcp_header || header > packet.size())
            return broken;
        return {Transport::Tcp, big16(packet, 0), big16(packet, 2), packet.subspan(header)};
    }
    return {Transport::Unknown, 0, 0, {}};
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
    Place add(int protocol, Endpoint from, Endpoint to)
    {
        // Both directions have one key: the smaller address and the smaller port come first.
        Half a{from.address, from.port}, b{to.address, to.port};
        Key key{protocol, {std::min(a.first, b.first), std::min(a.second, b.second)}, {std::max(a.first, b.first), std::max(a.second, b.second)}};
        auto [found, is_new] = flows.try_emplace(key, Flow{flows.size(), a});
        return {found->second.number, found->second.first != a};
    }

private:
    using Half = std::pair<std::uint32_t, std::uint16_t>;
    using Key = std::tuple<int, Half, Half>;
    struct Flow {
        std::size_t number;
        Half first; /* who sent the first packet */
    };
    std::map<Key, Flow> flows;
};

int main()
{
    Endpoint client{0xC000020A, 51000}, server{0xCB007107, 80};
    Flows flows;
    for (auto [from, to] : {std::pair{client, server}, std::pair{server, client}}) {
        Place p = flows.add(6, from, to);
        std::cout << from.port << " to " << to.port << ": conversation " << p.flow << (p.back ? ", back\n" : "\n");
    }
}
