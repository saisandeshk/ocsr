The tests use these types and call these two functions. An address is a number, so `192.0.2.7` is `0xC0000207`.

```cpp
using Bytes = std::span<const std::uint8_t>;

struct Ipv4 {
    int protocol, ttl;
    std::uint32_t from, to;
    bool fragment; /* only a part of a larger packet */
    Bytes data;    /* what the packet carries behind its header */
};

/* The packet at the start of these bytes, or nothing when it is not whole
   and valid. */
std::optional<Ipv4> read_ipv4(Bytes captured);

struct Route {
    std::uint32_t network;
    int bits;              /* 0 to 32: how many leading bits must match */
    std::uint32_t gateway; /* 0 when the network is right here */
};

/* Who gets a packet for this destination next: a gateway, or the
   destination itself. Nothing when no route matches. */
std::optional<std::uint32_t> next_hop(const std::vector<Route> &routes,
                                      std::uint32_t destination);
```

- There can be more bytes than the packet has: Ethernet fills up short frames. When there are fewer, the packet is not whole.
- A valid packet has version 4, lengths that fit together and the right checksum. Options are allowed.
- The routes come in any order. No two have the same network and number of bits.

They also run your program as `ipv4 <file>`. The file is the table of routes, and the bytes of one packet come as hexadecimal digits on the standard input, with blanks and line breaks anywhere between them:

```console
$ cat routes.txt
192.0.2.0/24 direct
0.0.0.0/0 via 198.51.100.1
$ echo 45000014 00000000 40002df6 c6336405 c0000207 | ./ipv4 routes.txt
192.0.2.7 directly
```

It prints one line: `203.0.113.9 through 198.51.100.1`, `192.0.2.7 directly` or `no route to 192.0.2.7`. When the packet is not valid, it says so on standard error and ends with status 1.

The binary tree of prefixes is for you to compare.
