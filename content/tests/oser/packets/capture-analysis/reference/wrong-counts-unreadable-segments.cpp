#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <exception>
#include <fstream>
#include <iostream>
#include <iterator>
#include <map>
#include <optional>
#include <span>
#include <sstream>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>

using Bytes = std::span<const std::uint8_t>;

/* A part of a frame that is not whole or contradicts itself. */
struct Unreadable : std::runtime_error {
    Unreadable() : std::runtime_error("unreadable") {}
};

/* The bytes of one layer. Nothing outside of them can be read through it. */
class View {
public:
    explicit View(Bytes bytes) : bytes(bytes) {}

    std::size_t size() const { return bytes.size(); }

    View part(std::size_t from, std::size_t size) const
    {
        if (from > bytes.size() || size > bytes.size() - from)
            throw Unreadable();
        return View(bytes.subspan(from, size));
    }

    View from(std::size_t begin) const { return part(begin, bytes.size() - std::min(begin, bytes.size())); }

    /* Numbers of the network: the high byte first. */
    std::uint32_t number(std::size_t at, std::size_t size) const
    {
        std::uint32_t n = 0;
        for (std::uint8_t byte : part(at, size).bytes)
            n = n << 8 | byte;
        return n;
    }

    std::string text(std::size_t at, std::size_t size) const
    {
        Bytes b = part(at, size).bytes;
        return {b.begin(), b.end()};
    }

private:
    Bytes bytes;
};

/* ---- The file ---- */

struct Record {
    std::uint64_t time; /* in microseconds */
    std::uint32_t original;
    Bytes frame;
};
struct Capture {
    std::vector<Record> records;
    bool complete = true;
};

static Capture read_capture(Bytes file)
{
    constexpr std::uint32_t magic = 0xa1b2c3d4, ethernet = 1;
    auto number = [&](std::size_t at, bool high_first) {
        std::uint32_t n = 0;
        for (std::size_t i = 0; i < 4; i++)
            n |= std::uint32_t{file[at + i]} << 8 * (high_first ? 3 - i : i);
        return n;
    };
    if (file.size() < 24)
        throw std::runtime_error("too short for a capture");
    const bool high_first = number(0, true) == magic;
    if (number(0, high_first) != magic || number(20, high_first) != ethernet)
        throw std::runtime_error("not a classic pcap file of Ethernet frames");

    Capture all;
    for (std::size_t at = 24; at < file.size();) {
        if (file.size() - at < 16 || number(at + 8, high_first) > file.size() - at - 16) {
            all.complete = false;
            break;
        }
        const std::uint32_t captured = number(at + 8, high_first);
        const std::uint64_t seconds = number(at, high_first);
        all.records.push_back({seconds * 1000000 + number(at + 4, high_first), number(at + 12, high_first),
                               file.subspan(at + 16, captured)});
        at += 16 + captured;
    }
    return all;
}

/* ---- Addresses and routes ---- */

static std::string text(std::uint32_t ip)
{
    std::string s;
    for (int shift = 24; shift >= 0; shift -= 8)
        s += (s.empty() ? "" : ".") + std::to_string(ip >> shift & 0xff);
    return s;
}

static std::uint32_t address(const std::string &dotted)
{
    unsigned a = 0, b = 0, c = 0, d = 0;
    std::sscanf(dotted.c_str(), "%u.%u.%u.%u", &a, &b, &c, &d);
    return a << 24 | b << 16 | c << 8 | d;
}

struct Route {
    std::uint32_t network;
    int bits;
    std::uint32_t gateway; /* 0 when the network is right here */
};

static std::vector<Route> read_routes(std::istream &in)
{
    std::vector<Route> routes;
    for (std::string network, how, gateway; in >> network >> how;) {
        Route route{address(network), std::stoi(network.substr(network.find('/') + 1)), 0};
        if (how == "via" && in >> gateway)
            route.gateway = address(gateway);
        routes.push_back(route);
    }
    return routes;
}

static std::string way_to(std::uint32_t to, const std::vector<Route> &routes)
{
    const Route *best = nullptr;
    for (const Route &r : routes) {
        std::uint32_t mask = r.bits ? ~std::uint32_t{0} << (32 - r.bits) : 0;
        if (((r.network ^ to) & mask) == 0 && (!best || r.bits > best->bits))
            best = &r;
    }
    if (!best)
        return "no route to " + text(to);
    return text(to) + (best->gateway ? " through " + text(best->gateway) : " directly");
}

/* ---- Connections ---- */

/* Positions from `begin` up to, but not including, `end`, in 64 bits, where nothing wraps. */
struct Range {
    std::int64_t begin, end;
};
static std::string text(const Range &r)
{
    const auto first = static_cast<std::uint32_t>(r.begin), last = static_cast<std::uint32_t>(r.end - 1);
    return std::to_string(first) + "-" + std::to_string(last);
}

/* What was seen of one direction of a connection. */
class Direction {
public:
    std::int64_t bytes = 0;

    /* The data in words: which of them are new. */
    std::string add(std::uint32_t sequence, bool syn, std::int64_t length, bool fin)
    {
        const std::int64_t begin = position(sequence) + syn, end = begin + length;
        std::string words;
        for (std::int64_t at = begin; at < end;) {
            auto next = seen.upper_bound(at); // the first range that begins behind this position
            const bool old = next != seen.begin() && std::prev(next)->second > at;
            std::int64_t stop = old ? std::prev(next)->second : next != seen.end() ? next->first : end;
            stop = std::min(stop, end);
            words += (old ? " again " : " new ") + text(Range{at, stop});
            bytes += old ? 0 : stop - at;
            at = stop;
        }
        insert(begin - syn, end + fin);
        return words;
    }

    std::string missing() const
    {
        std::string words;
        for (auto r = seen.begin(); r != seen.end() && std::next(r) != seen.end(); ++r)
            words += (words.empty() ? ", missing " : " ") + text(Range{r->second, std::next(r)->first});
        return words;
    }

private:
    std::map<std::int64_t, std::int64_t> seen; /* begin and end, with a gap between any two */

    std::int64_t position(std::uint32_t sequence) const
    {
        if (seen.empty())
            return sequence;
        const std::int64_t highest = seen.rbegin()->second - 1;
        return highest + static_cast<std::int32_t>(sequence - static_cast<std::uint32_t>(highest));
    }

    void insert(std::int64_t begin, std::int64_t end)
    {
        if (begin == end)
            return;
        auto r = seen.upper_bound(begin);
        if (r != seen.begin() && std::prev(r)->second >= begin)
            --r;
        while (r != seen.end() && r->first <= end) {
            begin = std::min(begin, r->first);
            end = std::max(end, r->second);
            r = seen.erase(r);
        }
        seen.emplace(begin, end);
    }
};

using Endpoint = std::pair<std::uint32_t, std::uint16_t>;
static std::string text(const Endpoint &e) { return text(e.first) + ":" + std::to_string(e.second); }

struct Connection {
    Endpoint opener, other;
    Direction there, back;
};

/* ---- The layers, from the outside in ---- */

class Analysis {
public:
    /* One line about a frame, without the time. */
    std::string describe(Bytes frame)
    {
        try {
            return ethernet(View(frame));
        } catch (const Unreadable &) {
            return "unreadable";
        }
    }

    void print_connections() const
    {
        for (const Connection &c : connections) {
            std::string there = text(c.opener), back = text(c.other);
            std::cout << there << " > " << back << " " << c.there.bytes << " bytes" << c.there.missing() << "\n"
                      << back << " > " << there << " " << c.back.bytes << " bytes" << c.back.missing() << "\n";
        }
    }

    void print_ways(const std::vector<Route> &routes) const
    {
        for (std::uint32_t to : destinations)
            std::cout << way_to(to, routes) << "\n";
    }

private:
    std::vector<Connection> connections;
    std::vector<std::uint32_t> destinations; /* each once, in the order in which they appeared */

    void remember(std::uint32_t destination)
    {
        if (std::ranges::find(destinations, destination) == destinations.end())
            destinations.push_back(destination);
    }

    std::string ethernet(View frame)
    {
        switch (frame.number(12, 2)) {
        case 0x0806:
            return arp(frame.from(14));
        case 0x0800:
            return ipv4(frame.from(14));
        default:
            return "other";
        }
    }

    static std::string arp(View message)
    {
        if (message.number(0, 4) != 0x00010800 || message.number(4, 2) != 0x0604)
            return "other"; // not about Ethernet and IPv4
        const std::uint32_t operation = message.number(6, 2);
        const View mac = message.part(8, 6);
        const std::string sender = text(message.number(14, 4)), target = text(message.number(24, 4));
        if (operation == 1)
            return "arp " + sender + " asks for " + target;
        if (operation != 2)
            return "other";
        char at[18];
        for (std::size_t i = 0; i < 6; i++)
            std::snprintf(at + 3 * i, 4, i < 5 ? "%02x:" : "%02x", mac.number(i, 1));
        return "arp " + sender + " is at " + at;
    }

    std::string ipv4(View captured)
    {
        const std::uint32_t first = captured.number(0, 1);
        const std::size_t header = (first & 0xf) * 4, total = captured.number(2, 2);
        if (first >> 4 != 4 || header < 20 || total < header)
            throw Unreadable();
        const View packet = captured.part(0, total); // what lies behind it only fills up the frame
        std::uint32_t sum = 0;
        for (std::size_t i = 0; i < header; i += 2)
            sum += packet.number(i, 2);
        const bool broken = sum % 0xffff != 0;
        if (packet.number(6, 2) & 0x3fff)
            return "other"; // a fragment

        const std::uint32_t from = packet.number(12, 4), to = packet.number(16, 4);
        switch (packet.number(9, 1)) {
        case 6:
            if (std::string line = tcp(from, to, packet.from(header)); !broken)
                return line;
            throw Unreadable();
        case 17:
            if (broken)
                throw Unreadable();
            return udp(from, to, packet.from(header));
        default:
            return "other";
        }
    }

    std::string udp(std::uint32_t from, std::uint32_t to, View datagram)
    {
        const std::size_t length = datagram.number(4, 2);
        const std::uint32_t port = datagram.number(2, 2);
        if (length < 8 || length > datagram.size())
            throw Unreadable();
        if (port != 53)
            return "other";
        const View message = datagram.part(8, length - 8);
        const bool reply = message.number(2, 2) & 0x8000;
        if (reply)
            return "other";
        const std::string name = question(message);
        remember(to);
        return "dns " + text(from) + " asks " + text(to) + " for " + name;
    }

    static std::string question(View message)
    {
        constexpr std::size_t header = 12;
        if (message.number(4, 2) == 0)
            throw Unreadable(); // a question that asks nothing
        std::string name;
        std::size_t at = header;
        while (std::uint32_t length = message.number(at, 1)) {
            if (length > 63)
                throw Unreadable();
            name += (name.empty() ? "" : ".") + message.text(at + 1, length);
            at += 1 + length;
        }
        message.number(at + 1, 4); // its type and class have to be there
        return name;
    }

    std::string tcp(std::uint32_t from, std::uint32_t to, View segment)
    {
        const Endpoint source{from, segment.number(0, 2)}, target{to, segment.number(2, 2)};
        const std::uint32_t sequence = segment.number(4, 4), flags = segment.number(13, 1);
        const std::size_t header = (segment.number(12, 1) >> 4) * 4;
        if (header < 20)
            throw Unreadable();
        const View data = segment.from(header);

        std::string names;
        const std::pair<std::uint32_t, const char *> all[] = {{2, "SYN"}, {1, "FIN"}, {4, "RST"}, {16, "ACK"}};
        for (auto [bit, name] : all)
            if (flags & bit)
                names += (names.empty() ? " " : "-") + std::string(name);

        Connection &c = connection(source, target);
        Direction &d = source == c.opener ? c.there : c.back;
        const std::string ranges = d.add(sequence, flags & 2, static_cast<std::int64_t>(data.size()), flags & 1);
        return "tcp " + text(source) + " > " + text(target) + names + ranges;
    }

    Connection &connection(const Endpoint &from, const Endpoint &to)
    {
        for (Connection &c : connections)
            if ((c.opener == from && c.other == to) || (c.opener == to && c.other == from))
                return c;
        remember(to.first);
        return connections.emplace_back(Connection{from, to, {}, {}});
    }
};

int main(int argc, char **argv)
{
    if (argc < 2 || argc > 3) {
        std::cerr << "usage: capture-analysis capture [routes]\n";
        return 2;
    }
    try {
        std::ifstream in(argv[1], std::ios::binary);
        if (!in)
            throw std::runtime_error("cannot be opened");
        const std::vector<std::uint8_t> file{std::istreambuf_iterator<char>(in), {}};
        const Capture capture = read_capture(file);

        Analysis analysis;
        for (const Record &r : capture.records) {
            const std::uint64_t since = r.time - capture.records.front().time;
            std::printf("%llu.%06llu %s\n", since / 1000000ull, since % 1000000ull, analysis.describe(r.frame).c_str());
        }
        std::fflush(stdout);
        analysis.print_connections();
        if (argc == 3) {
            std::ifstream table(argv[2]);
            analysis.print_ways(read_routes(table));
        }
        if (!capture.complete)
            throw std::runtime_error("ends inside a record");
    } catch (const std::exception &e) {
        std::cout.flush();
        std::cerr << argv[1] << ": " << e.what() << "\n";
        return 1;
    }
    return 0;
}
