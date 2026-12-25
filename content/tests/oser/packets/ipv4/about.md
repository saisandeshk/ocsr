The tests are in C++ and call these two functions.

```cpp
using address = std::uint32_t; /* 192.0.2.7 is 0xc0000207 */
using bytes = std::span<const std::uint8_t>;

struct packet {
    address source, destination;
    int protocol;        /* what the payload is: 6 is TCP, 17 is UDP */
    bool fragment;       /* only a part of a larger packet */
    bytes payload;       /* in the bytes that were given to decode */
    std::size_t missing; /* how many of its bytes were not captured */
};

/* The packet that these captured bytes begin with, or nothing when
   it has no valid header. */
std::optional<packet> decode(bytes captured);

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

/* Where a packet to this address goes next, or nothing when no route
   matches. */
std::optional<hop> next_hop(std::span<const route> routes, address to);
```

- A header is valid when all of it was captured, its version is 4, its two lengths agree with each other, and its checksum is right.
- Behind the packet the captured bytes can hold a filling. It is not part of the payload.
- When the end of the payload was not captured, the packet is still valid.
- The bits of a network behind its length are 0. No network is in the table twice.

`main` is yours: let it print a header and a table that you choose. A route table as a tree, and how it compares with the loop, is for you to judge.
