#include <cstdint>
#include <fstream>
#include <iostream>
#include <optional>
#include <span>
#include <sstream>
#include <string>
#include <vector>

using Bytes = std::span<const std::uint8_t>;

struct Ipv4 {
    int protocol, ttl;
    std::uint32_t from, to;
    bool fragment; /* only a part of a larger packet */
    Bytes data;    /* what the packet carries behind its header */
};

static std::uint32_t big(Bytes from)
{
    std::uint32_t n = 0;
    for (std::uint8_t byte : from)
        n = n << 8 | byte;
    return n;
}

// The sum of the 16-bit words, with every carry added again at the low end.
static std::uint32_t sum(Bytes header)
{
    std::uint32_t all = 0;
    for (std::size_t i = 0; i < header.size(); i += 2)
        all += big(header.subspan(i, 2));
    while (all > 0xffff)
        all = (all & 0xffff) + (all >> 16);
    return all;
}

std::optional<Ipv4> read_ipv4(Bytes captured)
{
    constexpr std::size_t shortest = 20;
    if (captured.size() < shortest || captured[0] >> 4 != 4)
        return std::nullopt;
    std::size_t header = (captured[0] & 0xf) * std::size_t{4}, total = big(captured.subspan(2, 2));
    if (header < shortest || total < header || total > captured.size())
        return std::nullopt;
    // The field holds the complement of the sum of all others, so together they make only ones.
    if (sum(captured.first(header)) != 0xffff)
        return std::nullopt;

    constexpr std::uint32_t more_fragments = 0x2000, offset = 0x1fff;
    return Ipv4{
        .protocol = captured[9],
        .ttl = captured[8],
        .from = big(captured.subspan(12, 4)),
        .to = big(captured.subspan(16, 4)),
        .fragment = (big(captured.subspan(6, 2)) & (more_fragments | offset)) != 0,
        .data = captured.subspan(header, total - header),
    };
}

struct Route {
    std::uint32_t network;
    int bits;              /* 0 to 32: how many leading bits must match */
    std::uint32_t gateway; /* 0 when the network is right here */
};

static bool matches(const Route &route, std::uint32_t destination)
{
    // To shift all 32 bits out of a number of 32 bits is not defined, and the default route needs just that.
    std::uint32_t mask = route.bits == 0 ? 0 : ~std::uint32_t{0} << (32 - route.bits);
    return ((route.network ^ destination) & mask) == 0;
}

std::optional<std::uint32_t> next_hop(const std::vector<Route> &routes, std::uint32_t destination)
{
    const Route *best = nullptr;
    for (const Route &route : routes)
        if (matches(route, destination) && (!best || route.bits > best->bits))
            best = &route;
    if (!best)
        return std::nullopt;
    return best->gateway ? best->gateway : destination;
}

static std::string text(std::uint32_t ip)
{
    std::string s;
    for (int shift = 24; shift >= 0; shift -= 8)
        s += (s.empty() ? "" : ".") + std::to_string(ip >> shift & 0xff);
    return s;
}

static std::uint32_t address(std::istream &in)
{
    std::uint32_t ip = 0;
    for (int i = 0; i < 4; i++) {
        unsigned part = 0;
        if (i)
            in.ignore(); // the dot
        in >> part;
        ip = ip << 8 | (part & 0xff);
    }
    return ip;
}

static std::vector<Route> read_routes(std::istream &in)
{
    std::vector<Route> routes;
    for (std::string line; std::getline(in, line);) {
        std::istringstream words(line);
        Route route{};
        std::string how;
        route.network = address(words);
        words.ignore(); // the slash
        words >> route.bits >> how;
        if (!words)
            continue;
        if (how == "via")
            route.gateway = address(words);
        routes.push_back(route);
    }
    return routes;
}

static std::vector<std::uint8_t> read_digits(std::istream &in)
{
    std::vector<std::uint8_t> bytes;
    for (char two[3] = {}; in >> two[0] >> two[1];)
        bytes.push_back(static_cast<std::uint8_t>(std::stoi(two, nullptr, 16)));
    return bytes;
}

int main(int argc, char **argv)
{
    if (argc != 2) {
        std::cerr << "usage: ipv4 routes\n";
        return 2;
    }
    std::ifstream table(argv[1]);
    if (!table) {
        std::cerr << argv[1] << ": cannot be opened\n";
        return 1;
    }
    std::vector<std::uint8_t> bytes = read_digits(std::cin);
    std::optional<Ipv4> packet = read_ipv4(bytes);
    if (!packet) {
        std::cerr << "this is no valid packet\n";
        return 1;
    }
    std::optional<std::uint32_t> hop = next_hop(read_routes(table), packet->to);
    if (!hop)
        std::cout << "no route to " << text(packet->to) << "\n";
    else if (*hop == packet->to)
        std::cout << text(packet->to) << " directly\n";
    else
        std::cout << text(packet->to) << " through " << text(*hop) << "\n";
    return 0;
}
