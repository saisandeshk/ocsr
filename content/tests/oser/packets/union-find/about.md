The tests write commands to standard input and compare what the program prints. The first line names all hosts.

```
$ ./groups
A B C D
link A B
3
link C D
2
same A C
no
link B C
1
link A B
1
same A D
yes
```

- `link` adds a link between two hosts and prints how many groups there are after it.
- `same` prints `yes` when the two hosts are in the same group, and `no` when not.
- A link can come twice, and can lead from a host to itself.
- All commands are correct and name hosts of the first line.
- With 100,000 hosts and 200,000 commands the program is done within two seconds, whatever the order of the links is.

Counting the hops to the parents, and the comparison with a fresh search after each link, are for you to do. Keep them out of what the program prints here.
