The tests give the network on standard input and the two hosts as arguments, and read what the program prints.

```
$ printf 'A B\nB C\nC A\nC D\nE\n' | ./hops A D
reachable A C D B
inspected 8
path A C D
$ printf 'A B\nB C\nC A\nC D\nE\n' | ./hops A E
reachable A C D B
inspected 8
no path
```

- A line of the network is a link between two hosts, or the name of one host. A host can have both kinds of lines. No link is there twice, and none leads from a host to itself.
- `reachable` lists each host that the depth-first search visits, the first one included, once and in any order.
- `inspected` is how many entries of neighbor lists this search looked at. When each host is visited once, that is one for each end of each link it can reach.
- `path` is one with as few links as possible. If there are several, any of them is right. From a host to itself the path is only this host.
- If one of the two hosts is not in the network, the program prints nothing on standard output, a message on standard error, and ends with status 2. Otherwise it ends with status 0.

Networks in the tests have up to 2,000 hosts.
