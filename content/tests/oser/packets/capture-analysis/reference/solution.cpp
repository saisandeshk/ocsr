#include <algorithm>
#include <arpa/inet.h>
#include <bit>
#include <cstddef>
#include <cstdint>
#include <format>
#include <fstream>
#include <iostream>
#include <iterator>
#include <map>
#include <optional>
#include <span>
#include <stdexcept>
#include <string>
#include <utility>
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

static std::string ip(std::uint32_t address)
{
    return std::format("{}.{}.{}.{}", address >> 24, address >> 16 & 0xff, address >> 8 & 0xff, address & 0xff);
}

/* The file. */

/* The records of a classic capture file with Ethernet frames, one after the other. */
class capture {
    std::vector<std::uint8_t> file;
    std::size_t at = 24; /* behind the header of the file */
    bool high_first = false;

    std::uint32_t number(std::size_t from) const /* in the byte order of the file */
    {
        const std::uint32_t n = big(bytes(file).subspan(from, 4));
        return high_first ? n : std::byteswap(n);
    }

public:
    struct record {
        std::uint32_t seconds, micros;
        bytes frame; /* what was captured of it */
    };

    explicit capture(const char *path)
    {
        std::ifstream in(path, std::ios::binary);
        file.assign(std::istreambuf_iterator<char>(in), {});
        if (!in.good() && !in.eof())
            throw std::runtime_error("cannot be read");
        if (file.size() < at)
            throw std::runtime_error("is too short for a capture");
        high_first = big(bytes(file).first(4)) == 0xa1b2c3d4;
        if (number(0) != 0xa1b2c3d4)
            throw std::runtime_error("is not a classic capture with microseconds");
        if (number(20) != 1)
            throw std::runtime_error("does not hold Ethernet frames");
    }

    /* Nothing at the end of the file, and also when the next record is cut: then `cut` says so. */
    std::optional<record> next()
    {
        if (file.size() - at < 16 || file.size() - at - 16 < number(at + 8))
            return {};
        const record r{ number(at), number(at + 4), bytes(file).subspan(at + 16, number(at + 8)) };
        at += 16 + r.frame.size();
        return r;
    }
    bool cut() const
    {
        return at < file.size();
    }
};

/* The layers. Each decoder gets only the bytes that the layer around it leaves for it. */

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

enum class outcome { good, incomplete, unknown_protocol };

/* A TCP segment or a UDP datagram. Unless the outcome is good, all else is 0. */
struct segment {
    outcome result;
    std::uint16_t source = 0, destination = 0; /* the ports */
    std::size_t begin = 0, end = 0;            /* the application's data: from begin to before end */
};

/* `payload` is what an IPv4 packet with this protocol number carries. */
segment decode(int protocol, bytes payload)
{
    if (protocol != 6 && protocol != 17)
        return { outcome::unknown_protocol };
    const bool tcp = protocol == 6;
    const std::size_t shortest = tcp ? 20 : 8;
    if (payload.size() < shortest)
        return { outcome::incomplete };
    /* TCP says where its header ends and goes on to the end of the packet. UDP says how long all of it is. */
    const std::size_t begin = tcp ? std::size_t(payload[12] >> 4) * 4 : 8;
    const std::size_t end = tcp ? payload.size() : big(payload.subspan(4, 2));
    if (begin < shortest || begin > end || end > payload.size())
        return { outcome::incomplete };
    return { outcome::good, std::uint16_t(big(payload.first(2))), std::uint16_t(big(payload.subspan(2, 2))), begin, end };
}

/* The first question of a DNS message, or nothing when it has none. */
static std::optional<std::string> first_question(bytes message)
{
    if (message.size() < 12 || big(message.subspan(4, 2)) == 0)
        return {};
    std::string name;
    bytes rest = message.subspan(12);
    while (!rest.empty() && rest[0] != 0) {
        const std::size_t length = rest[0];
        if (length > 63 || length >= rest.size()) /* a pointer has no place in the first question */
            return {};
        name += (name.empty() ? "" : ".") + std::string(rest.begin() + 1, rest.begin() + 1 + std::ptrdiff_t(length));
        rest = rest.subspan(1 + length);
    }
    if (rest.size() < 5)
        return {};
    return std::format("{}, type {}", name, big(rest.subspan(1, 2)));
}

/* What becomes of them. */

/* The positions of one direction that were seen. Inside they are counted on where the sequence numbers begin again at 0. */
class seen {
    using position = std::int64_t;
    std::map<position, position> ranges; /* begin and end, which is behind the last one. They never touch. */

public:
    struct piece {
        position begin, end;
        bool fresh;
    };

    /* What of this segment is new and what is not, in order. */
    std::vector<piece> add(std::uint32_t number, position length)
    {
        /* The number means the position that is nearest to the end of what was seen. */
        const position end = ranges.empty() ? number : ranges.rbegin()->second;
        const position first = end + std::int32_t(number - std::uint32_t(end)), behind = first + length;
        std::vector<piece> pieces;
        if (length == 0)
            return pieces;

        position at = first, whole_begin = first, whole_end = behind;
        auto r = ranges.upper_bound(first);
        if (r != ranges.begin() && std::prev(r)->second >= first)
            --r;
        while (r != ranges.end() && r->first <= behind) { /* each range that overlaps or touches becomes a part of this one */
            if (r->first > at)
                pieces.push_back({ at, r->first, true });
            if (const position b = std::max(at, r->first), e = std::min(behind, r->second); b < e)
                pieces.push_back({ b, e, false });
            at = std::max(at, r->second);
            whole_begin = std::min(whole_begin, r->first);
            whole_end = std::max(whole_end, r->second);
            r = ranges.erase(r);
        }
        if (at < behind)
            pieces.push_back({ at, behind, true });
        ranges.emplace(whole_begin, whole_end);
        return pieces;
    }

    /* The ranges between the first and the last position that were not seen. */
    std::vector<piece> gaps() const
    {
        std::vector<piece> all;
        for (auto r = ranges.begin(); r != ranges.end() && std::next(r) != ranges.end(); ++r)
            all.push_back({ r->second, std::next(r)->first, false });
        return all;
    }

    position count() const
    {
        position n = 0;
        for (const auto &[begin, end] : ranges)
            n += end - begin;
        return n;
    }
};

static std::string shown(const seen::piece &p)
{
    return std::format("{}-{}", std::uint32_t(p.begin), std::uint32_t(p.end - 1));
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

static address parse(const std::string &text)
{
    in_addr a;
    if (inet_pton(AF_INET, text.c_str(), &a) != 1)
        throw std::runtime_error("\"" + text + "\" is not an address");
    return ntohl(a.s_addr);
}

/* Lines such as "0.0.0.0/0 192.0.2.1 eth0" and "192.0.2.0/24 direct eth0". */
static std::vector<route> read_routes(const char *path)
{
    std::ifstream in(path);
    if (!in)
        throw std::runtime_error("cannot be read");
    std::vector<route> routes;
    for (std::string network, gateway, device; in >> network >> gateway >> device;) {
        const std::size_t slash = network.find('/');
        if (slash == std::string::npos)
            throw std::runtime_error("\"" + network + "\" has no length");
        routes.push_back({ parse(network.substr(0, slash)), std::stoi(network.substr(slash + 1)),
                           gateway == "direct" ? 0 : parse(gateway), device });
    }
    return routes;
}

class analysis {
    using end_point = std::pair<address, std::uint16_t>;
    struct direction {
        end_point from, to;
        seen positions;
        std::int64_t data = 0; /* how many different bytes */
    };
    std::vector<direction> directions; /* two for each conversation, one after the other */
    std::map<std::pair<end_point, end_point>, std::size_t> places;
    std::vector<address> destinations;

    static std::string name(const end_point &p)
    {
        return std::format("{}:{}", ip(p.first), p.second);
    }

    direction &of(const end_point &from, const end_point &to)
    {
        auto [at, fresh] = places.try_emplace({ from, to }, directions.size());
        if (fresh) {
            places.emplace(std::pair{ to, from }, directions.size() + 1);
            directions.push_back({ from, to, {} });
            directions.push_back({ to, from, {} });
        }
        return directions[at->second];
    }

    static std::string arp(bytes message)
    {
        if (message.size() < 28 || big(message.first(4)) != 0x00010800 || big(message.subspan(4, 2)) != 0x0604)
            return "arp cannot be read";
        const std::uint32_t operation = big(message.subspan(6, 2));
        const address sender = big(message.subspan(14, 4)), target = big(message.subspan(24, 4));
        if (operation == 1)
            return std::format("arp who has {}, tell {}", ip(target), ip(sender));
        if (operation == 2)
            return std::format("arp {} is at {:02x}:{:02x}:{:02x}:{:02x}:{:02x}:{:02x}", ip(sender), message[8],
                               message[9], message[10], message[11], message[12], message[13]);
        return "arp cannot be read";
    }

    std::string tcp(const packet &p, const segment &s)
    {
        const std::uint32_t number = big(p.payload.subspan(4, 4));
        const int flags = p.payload[13];
        const bool fin = flags & 1, syn = flags & 2;
        const auto length = std::uint32_t(p.payload.size() + p.missing - s.begin); /* on the wire */

        direction &way = of({ p.source, s.source }, { p.destination, s.destination });
        std::string text = "tcp " + name(way.from) + " > " + name(way.to);
        for (auto [bit, flag] : { std::pair{ 2, " SYN" }, { 1, " FIN" }, { 4, " RST" }, { 16, " ACK" } })
            if (flags & bit)
                text += flag;
        way.positions.add(number, syn);
        for (const seen::piece &piece : way.positions.add(number + syn, length)) {
            text += ", " + shown(piece) + (piece.fresh ? " new" : " again");
            if (piece.fresh)
                way.data += piece.end - piece.begin;
        }
        way.positions.add(number + syn + length, fin);
        return text;
    }

    std::string ipv4(bytes frame)
    {
        const std::optional<packet> p = decode(frame);
        if (!p)
            return "ip cannot be read";
        if (std::ranges::find(destinations, p->destination) == destinations.end())
            destinations.push_back(p->destination);
        const std::string way = ip(p->source) + " > " + ip(p->destination);
        if (p->fragment)
            return "ip " + way + " fragment";

        const segment s = decode(p->protocol, p->payload);
        const std::string kind = p->protocol == 6 ? "tcp " : "udp ";
        if (s.result == outcome::unknown_protocol)
            return std::format("ip {} protocol {}", way, p->protocol);
        if (s.result == outcome::incomplete)
            return kind + way + " cannot be read";
        if (p->protocol == 6)
            return tcp(*p, s);

        const std::string ends = name({ p->source, s.source }) + " > " + name({ p->destination, s.destination });
        const bytes data = p->payload.subspan(s.begin, s.end - s.begin);
        if (s.destination != 53 || (data.size() > 2 && data[2] & 0x80)) /* this bit marks an answer */
            return std::format("udp {} {} bytes", ends, data.size());
        const auto question = first_question(data);
        return "dns " + ends + (question ? " asks for " + *question : " cannot be read");
    }

public:
    /* What there is to say about this frame, or nothing. */
    std::optional<std::string> add(bytes frame)
    {
        if (frame.size() < 14)
            return "frame cannot be read";
        switch (big(frame.subspan(12, 2))) {
        case 0x0806:
            return arp(frame.subspan(14));
        case 0x0800:
            return ipv4(frame.subspan(14));
        default:
            return {};
        }
    }

    void print_totals() const
    {
        for (const direction &d : directions) {
            std::string missing;
            for (const seen::piece &gap : d.positions.gaps())
                missing += ' ' + shown(gap);
            std::cout << "total " << name(d.from) << " > " << name(d.to) << ' ' << d.data << " bytes, missing"
                      << (missing.empty() ? " nothing" : missing) << '\n';
        }
    }

    void print_routes(const std::vector<route> &routes) const
    {
        for (address to : destinations) {
            const std::optional<hop> way = next_hop(routes, to);
            std::cout << "route " << ip(to)
                      << (!way             ? " nowhere"
                          : way->next == to ? " direct " + way->device
                                            : " via " + ip(way->next) + ' ' + way->device)
                      << '\n';
        }
    }
};

int main(int argc, char **argv)
{
    if (argc != 2 && argc != 3) {
        std::cerr << "usage: flowview CAPTURE [ROUTES]\n";
        return 2;
    }
    const char *path = argv[argc - 1]; /* the one that is read now, for the message */
    try {
        const std::vector<route> routes = argc == 3 ? read_routes(path) : std::vector<route>();
        path = argv[1];
        capture file(path);

        std::vector<std::pair<std::int64_t, bytes>> frames; /* by the time in microseconds */
        while (auto record = file.next())
            frames.emplace_back(std::int64_t{ record->seconds } * 1000000 + record->micros, record->frame);
        std::ranges::stable_sort(frames, {}, [](const auto &f) { return f.first; });

        analysis all;
        for (const auto &[time, frame] : frames)
            if (const auto text = all.add(frame)) {
                const std::int64_t since = time - frames[0].first;
                std::cout << std::format("{}.{:06} {}\n", since / 1000000, since % 1000000, *text);
            }
        all.print_totals();
        if (argc == 3)
            all.print_routes(routes);
        if (file.cut()) {
            std::cerr << path << " ends inside a record\n";
            return 1;
        }
        return 0;
    } catch (const std::exception &e) {
        std::cerr << path << ' ' << e.what() << '\n';
        return 2;
    }
}
