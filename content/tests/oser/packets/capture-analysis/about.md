The tests run your program as `capture-analysis <capture> [<routes>]` on captures they make themselves. Bring the decoders of the exercises before, in this file or beside it.

It prints one line for each record: the time since the first record in seconds, and then what the frame carries.

```
0.000000 arp 192.0.2.10 asks for 192.0.2.1
0.000200 arp 192.0.2.1 is at 02:00:00:00:00:01
0.001000 dns 192.0.2.10 asks 192.0.2.53 for demo.test
0.002000 other
0.010000 tcp 192.0.2.10:51000 > 203.0.113.7:80 SYN
0.020000 tcp 203.0.113.7:80 > 192.0.2.10:51000 SYN-ACK
0.020100 tcp 192.0.2.10:51000 > 203.0.113.7:80 ACK
0.021000 tcp 192.0.2.10:51000 > 203.0.113.7:80 ACK new 1-60
0.022000 tcp 192.0.2.10:51000 > 203.0.113.7:80 ACK again 41-60 new 61-80
0.030000 unreadable
```

- `dns` is a question to UDP port 53. Its line has the name of the first question.
- `tcp` has the names of the flags `SYN`, `FIN`, `RST` and `ACK` that are set, in this order. The ranges are the sequence numbers of the data, as in the exercise on TCP, but without the positions of SYN and FIN.
- `unreadable` is a frame, or an ARP, IPv4, TCP, UDP or DNS part in it, that is not whole or that contradicts itself. A checksum that is wrong counts only in the IPv4 header.
- `other` is everything else, such as replies from a name server, fragments and other protocols.

Then come two lines for every TCP connection, in the order in which they began. The first is for the direction of its first segment. They say how many different data bytes were seen, and which positions between the lowest and the highest are missing. SYN and FIN have positions here too.

```
192.0.2.10:51000 > 203.0.113.7:80 80 bytes
203.0.113.7:80 > 192.0.2.10:51000 100 bytes, missing 61-70
```

With a table of routes, as in the exercise on IPv4, the last lines say who gets the packets for each address that was asked for a name or that a connection was opened to, once each and in the order in which they appear. That is the destination of the first segment, or of the question:

```
192.0.2.53 directly
203.0.113.7 through 192.0.2.1
```

When the file ends inside a record, all this is printed for the records before it. Then the program says so on standard error and ends with status 1, as it does for a file that it cannot use.

The topology, the latencies and which question belongs to which connection are for you.
