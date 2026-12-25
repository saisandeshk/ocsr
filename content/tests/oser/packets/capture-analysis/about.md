The tests write captures and compare what the program prints, line by line.

```
$ cat routes.txt
0.0.0.0/0 192.0.2.1 eth0
192.0.2.0/24 direct eth0
$ ./flowview visit.pcap routes.txt
0.000000 arp who has 192.0.2.1, tell 192.0.2.7
0.000420 arp 192.0.2.1 is at 02:00:00:00:00:01
0.001000 dns 192.0.2.7:50000 > 198.51.100.53:53 asks for example.org, type 1
0.021000 udp 198.51.100.53:53 > 192.0.2.7:50000 45 bytes
0.022000 tcp 192.0.2.7:51000 > 203.0.113.80:80 SYN
0.042000 tcp 203.0.113.80:80 > 192.0.2.7:51000 SYN ACK
0.042100 tcp 192.0.2.7:51000 > 203.0.113.80:80 ACK
0.043000 tcp 192.0.2.7:51000 > 203.0.113.80:80 ACK, 1001-1080 new
0.063000 tcp 192.0.2.7:51000 > 203.0.113.80:80 ACK, 1061-1080 again
total 192.0.2.7:51000 > 203.0.113.80:80 80 bytes, missing nothing
total 203.0.113.80:80 > 192.0.2.7:51000 0 bytes, missing nothing
route 198.51.100.53 via 192.0.2.1 eth0
route 192.0.2.7 direct eth0
route 203.0.113.80 via 192.0.2.1 eth0
```

**The timeline**

- The lines are in the order of time, which is not always the order of the file. Times count from the first record. Records with the same time keep the order of the file.
- `dns` is a datagram to port 53 with a question, that is, a DNS message whose QR bit is 0. Its first question counts. All other datagrams are `udp`, with the number of data bytes.
- `tcp` has the flags that are set, in the order `SYN FIN RST ACK`. Other flags are left out. Then come the ranges of the data as in the [reassembly](N02d.md), without the positions of `SYN` and `FIN`. The ranges follow from the lengths in the headers, also when the end of the data was not captured.
- `ip A > B protocol 1` stands for any protocol but TCP and UDP, and `ip A > B fragment` for every fragment.
- What is cut or makes no sense is marked: `frame cannot be read`, `arp cannot be read` (also for what was `other ARP` in the first step), `ip cannot be read` for a header that is not valid, `tcp A > B cannot be read` and `udp A > B cannot be read` without ports, and `dns A:50000 > B:53 cannot be read`. A UDP datagram has to be captured to its end.
- Frames with neither ARP nor IPv4 get no line.

**After it**

- `total` comes twice for each TCP conversation, in the order in which they began. The direction of its first packet is first. The bytes are data, each position counted once. `missing` are ranges between the first and the last position that was seen in this direction, now with `SYN` and `FIN`.
- `route` comes only with a route table, once for each destination address, in the order in which they appear in the timeline: `via` the gateway, `direct`, or `route 198.51.100.53 nowhere`. A `fragment` has a destination too.

Files that end inside a record, and those that are no capture of Ethernet frames, are treated as in the [first step](N02a.md). The records before the cut are shown with all of the above.

Two connections with the same addresses and ports do not come up. The topology file, which connection belongs to which DNS question, and what a gap means, are for you to work out.

You need your code of the earlier steps. Copy it into this file, or keep it beside this one and include it.
