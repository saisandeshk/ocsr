The tests write small captures and compare what the program prints about them.

```
$ ./ethernet home.pcap
1 1700000000.000000 who has 192.0.2.7, tell 192.0.2.1 at 02:00:00:00:00:01
2 1700000000.000420 192.0.2.7 is at 02:00:00:00:00:07, answer to 1
5 1700000003.100000 192.0.2.9 is at 02:00:00:00:00:09, answer to nothing
6 1700000003.200000 incomplete
```

- Each line begins with the number of the record in the file, from 1 on, and its time as the file has it, with six digits behind the point.
- Records that carry no ARP get no line, but they count.
- All addresses are those inside the ARP message.
- A reply answers the last request before it that asked for the address the reply is about, and came from the host the reply goes to. Without such a request it is an `answer to nothing`.
- `incomplete` means that the captured bytes end inside the Ethernet header or inside the ARP message.
- `other ARP` stands for a message with other address types, address lengths or operations than requests and replies between Ethernet and IPv4 addresses.
- The file can come from a machine with the other byte order.
- If the file ends inside a record, the program prints the lines of the records before it, a message on standard error, and ends with status 1.
- A file that cannot be read, has no classic header with the magic number `a1b2c3d4`, or has another link type than Ethernet, gives a message on standard error, no output and status 2.
