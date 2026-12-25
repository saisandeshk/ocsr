The tests run your program in two ways, on programs that they have started.

`mapview <pid>` prints one line for every mapping of a file whose contents can be executed: the range, the permissions, the offset in the file and its path, as `/proc/<pid>/maps` writes them and in the same order. That includes the program itself, its loader and its libraries.

```console
$ ./mapview 4711
5594f7c02000-5594f7c06000 r-xp 00002000 /usr/bin/sleep
7f1d3c628000-7f1d3c7b0000 r-xp 00028000 /usr/lib/x86_64-linux-gnu/libc.so.6
```

`mapview <pid> <address>...` says where each address lies: the address as it was given, then the permissions of its mapping and what the last column of `maps` says about it. That is a path or a name such as `[heap]`. A mapping without either is `anonymous`.

```console
$ ./mapview 4711 0x5594f7c02a10 0x7ffc51b3e1c4 0x10
0x5594f7c02a10 r-xp /usr/bin/sleep
0x7ffc51b3e1c4 rw-p [stack]
0x10 not mapped
```

- Addresses are given in hexadecimal and use all 64 bits.
- A path can contain blanks, and it can be long.
- When there is no such process, the program prints nothing on standard output, says so on standard error and ends with status 1.

The small target program, `readelf` and the comparison of two launches are for you. The tests bring a target of their own.
