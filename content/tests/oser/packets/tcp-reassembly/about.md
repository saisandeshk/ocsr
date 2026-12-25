The tests run your program. Each line of its standard input is one segment: its direction `>` or `<`, its sequence number, its flags and the number of its data bytes. The flags are letters, of which `S` for SYN and `F` for FIN take a position. `-` means none.

For each segment it prints the direction, and then the positions of the segment in their order, as ranges that are `new` or that this direction had before, `again`. Neighbors of the same kind are one range. A segment without any position has `nothing`.

After the last segment comes a line for each direction that had one, `>` first. It says how many different data bytes were seen, and which positions between the lowest and the highest are missing.

```console
$ ./tcp-reassembly
> 99 S 0
> 100 A 10
> 105 A 10
< 7000 A 0
> 120 AF 5
^D
> new 99-99
> new 100-109
> again 105-109 new 110-114
< nothing
> new 120-125
> 20 bytes, missing 115-119
< 0 bytes
```

- With SYN the data begin one position after the sequence number. The position of FIN is the one behind the data.
- The two directions number their bytes separately.
- Position 0 comes after 4294967295, so a range can be `4294967290-3`. Every sequence number means the position that is nearest to the highest one of its direction so far. A connection can carry more than 4 GB, and then numbers come again for bytes that are new.
- A segment has at most 1,000,000,000 bytes, more than one by one can be looked at.
- Several missing ranges are divided by a blank: `missing 115-119 130-139`.

Whether something is missing because it was lost or because the recorder did not see it, no program can know. Round-trip times are for you.
