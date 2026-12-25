The tests give the network on standard input and the two hosts as arguments, and read what the program prints.

```
$ printf 'A C 9\nA B 2\nB C 3\nD\n' | ./delays A C
hops A C
path A B C
delay 5
next B
$ printf 'A C 9\nA B 2\nB C 3\nD\n' | ./delays A D
no path
```

- A line of the network is a link between two hosts with its delay, which is the same both ways, or the name of one host. No link is there twice, and none leads from a host to itself.
- `hops` is a path with as few links as possible, as in the [step before](N02e.md). `path` is one with the least delay, `delay` is that delay, and `next` is the second host of `path`. Of several best paths any is right.
- The two hosts are different.
- A delay is a whole number from 0 to 9223372036854775807. If another one is in the network, the whole network is refused.
- The delay of a path has the same limit. If even the least delay is larger, that is an error. Larger sums on other paths are not.
- After an error, or with a host that is not in the network, the program prints nothing on standard output, a message on standard error, and ends with status 2. Otherwise it ends with status 0.

Networks in the tests have up to 2,000 hosts and 10,000 links. A scan of the table is fast enough for that. How many steps you save with a queue is for you to count.
