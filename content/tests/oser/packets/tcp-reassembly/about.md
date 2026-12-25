The tests write a list of segments to standard input and compare what the program prints.

```
$ printf '> 100 10\n> 105 10\n> 130 5 FIN ACK\n< 700 0 ACK\n' | ./reassembly
> 100-109 new
> 105-109 again, 110-114 new
> 130-135 new
< nothing
> 21 positions, missing 115-129
```

A line of input is a direction (`>` or `<`), a sequence number, the number of data bytes, and then the names of the flags, if there are any. Of these only `SYN` and `FIN` matter here. All lines are correct.

- Each segment gets a line with its positions in order. Those that no earlier segment in this direction had are `new`, the others are seen `again`. Neighbors of the same kind are one range. Both ends of a range belong to it.
- `SYN` takes the position before the data and `FIN` the one behind them.
- A segment that takes no position gets `nothing`.
- After the last segment there is one more line for each direction in which a position was seen, `>` before `<`: how many different ones, and which ranges are missing between the first and the last of them, or `missing nothing`. Several ranges have a space between them.
- Positions are printed as sequence numbers, from 0 to 4294967295, also when a range goes over the wrap: `4294967290-3` has ten positions.
- A sequence number means the position nearest to the highest one seen so far in its direction. It can be before the first one.
- To get around the numbers with few lines, a segment can have up to 1,000,000,000 bytes.

Round-trip times, and what a missing range means, are for you to think about.
