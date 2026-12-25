The tests run your program as `./vmsim fifo <frames>` or `./vmsim clock <frames>`. Its standard input has one command per line. Ranges do not overlap, and their ends do not belong to them:

```console
$ cat trace.txt
map 0x1000 0x4000 rw
write 0x1000 42
read 0x2000
read 0x3000
read 0x1000
read 0x4000
$ ./vmsim fifo 2 < trace.txt
0x2000 = 0
page 1 leaves
0x3000 = 0
page 2 leaves
0x1000 = 42
0x4000 is not mapped
tlb misses 4
page faults 4
evictions 2
```

- `map` ends with `r` or `rw`. A write to a page with `r` is refused: `0x1000 is read-only`.
- An access that is refused changes nothing and is not counted.
- Pages have 4096 bytes and are full of zeros at first. A `write` stores one byte, from 0 to 255. Addresses are printed as they were written.
- Both policies follow the rules of [that step](06e.md). The clock marks a page at every access that is not refused.
- The translation cache has four entries. When all are in use, the one that came in first leaves. When a page loses its frame, its entry is gone too.
