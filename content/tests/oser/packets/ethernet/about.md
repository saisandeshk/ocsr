The tests use these types and call these two functions. An IPv4 address is a number, so `192.0.2.7` is `0xC0000207`.

```cpp
using Bytes = std::span<const std::uint8_t>;

struct Record {
    std::uint64_t time;     /* in microseconds */
    std::uint32_t original; /* the size of the frame on the wire */
    Bytes frame;            /* what was captured of it: a view of the file */
};
struct Capture {
    std::vector<Record> records;
    bool complete; /* false when the file ends inside a record */
};

/* Reads a whole file. Throws std::runtime_error when it is not a classic
   pcap file of Ethernet frames. */
Capture read_capture(Bytes file);

struct Arp {
    bool reply; /* otherwise it is a request */
    std::array<std::uint8_t, 6> sender_mac, target_mac;
    std::uint32_t sender_ip, target_ip;
};

/* The ARP message that a frame carries, or nothing. */
std::optional<Arp> read_arp(Bytes frame);
```

- A capture can be written in either byte order.
- When a record is not complete, the records before it are still there.
- `read_arp` returns nothing for every frame that does not hold a whole request or reply about Ethernet and IPv4 addresses.

They also run your program as `ethernet <file>`. It prints the requests and replies, one to a line, in the order of the file. After them comes a line for every question that got no answer later in the file, once for each pair of addresses and in the order in which they were first asked:

```
192.0.2.1 asks for 192.0.2.7
192.0.2.1 asks for 192.0.2.9
192.0.2.7 is at 02:00:00:00:00:07
no answer to 192.0.2.1 from 192.0.2.9
```

A reply answers a question when it comes from the address that was asked for and goes to the one who asked. When the file cannot be read, or ends inside a record, the program says so on standard error and ends with status 1. What it found before the broken record is printed all the same.
