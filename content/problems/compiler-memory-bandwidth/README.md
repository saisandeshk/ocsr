---
name: compiler-memory-bandwidth
title: All passes over one piece, and then the next
tags: [compilers, caches, performance]
difficulty: Intermediate
---

## Statement

A program goes over an array of a gigabyte ten times: it scales, adds, clips, scales again. No cache holds a gigabyte, so in each of the ten passes everything comes from the memory again. But most of these passes need not see the whole array. One can do all ten on the first megabyte, then all ten on the second, and so on. The arithmetic is the same, and only the first pass over each piece has to wait for the memory.

A level of the memory is a tuple `(name, holds, speed)`: how many bytes it holds, and how many it delivers per second. The levels come in a list from the smallest to the largest. The last one is the memory itself and holds everything.

Write three functions.

- `home(size, levels)` returns the first level that has room for `size` bytes.
- `seconds(size, passes, block, levels, start)` returns the time for `passes` passes over an array of `size` bytes, piece by piece. A piece has `block` bytes, and the last one may be smaller. The first pass over a piece reads from the memory, and the others from the piece's home. Every pass over every piece costs `start` seconds more, for the loop that begins there.
- `best_block(size, passes, levels, start)` tries the sizes of all levels that are smaller than the array, and the whole array in one piece. It returns the pair of the best size and its time.

### Example

A gigabyte and ten passes. Pieces for the first cache are read the fastest, and there are so many of them that beginning all these loops costs more than it saves.

```python
levels = [("L1", 32e3, 200e9), ("L2", 1e6, 80e9),
          ("L3", 32e6, 30e9), ("memory", float("inf"), 10e9)]
for block in (32e3, 1e6, 32e6, 1e9):
    where = home(block, levels)[0]
    print(where, round(seconds(1e9, 10, block, levels, start=1e-6), 3))
print(best_block(1e9, 1, levels, start=1e-6)[0])
```

```text output
L1 0.457
L2 0.223
L3 0.4
memory 1.0
1000000000.0
```

The last line is the best size for a single pass. There, pieces are of no use.

### Rules

- A piece fits into a level if it is not larger than what the level holds.
- `size`, `passes`, `block` and `start` are above 0. `block` may be larger than the array, which then is one piece.
- If two sizes take equally long, the smaller one wins.

### Hints

<details>
<summary>Hint 1: how many pieces?</summary>

`divmod(size, block)` gives the number of full ones and what is left. What is left is a piece as well, unless it is 0, and it may have another home.

</details>

<details>
<summary>Hint 2: the time for one piece</summary>

It has three parts: the first pass, the other passes, and the starts of all passes.

</details>

## Theory

### The working set

What a loop touches again and again is its *working set*. Its size decides which level answers. If one measures how fast an array can be read and lets it grow, the speed is constant for a while and then falls in steps, one for each cache that has become too small. The passes of this problem have the whole array as their working set, or one piece, whichever way the loops stand.

### Why not the smallest piece?

With $k$ pieces and $R$ passes, the loop starts $k R$ times. The time for reading the first pass is the same for each size of the piece. So smaller pieces win only as long as the faster cache saves more than the additional starts cost. In practice the second cache is often the right one: large enough for long loops, and several times faster than the memory.

## Explanation

The rest needs a home of its own: the last 200 kB of an array may fit into a cache that is too small for the full pieces.

Compilers call this *loop fusion* with *strip mining*, and databases call it *vectorized execution*: DuckDB sends 2,048 rows at a time through all steps of a query, and not one whole column after the other. NumPy cannot do it. In `np.clip(x * a + b, 0, 1)` each operation goes over the whole array, and writes a temporary one that comes from the memory again. `numexpr`, or a compiler such as the one behind `torch.compile`, does all steps for a piece at once.

It only works if a pass needs nothing from pieces that come later. A mean over the whole array has to be known before it can be subtracted, and so the subtraction has to wait for a pass of its own.

## Afterwards

<details>
<summary>Ten passes over an array that is larger than every cache: how does one get rid of most of the waiting?</summary>

By doing all ten on a piece that fits into a cache, and then going on to the next piece. Then only one of the ten passes reads from the memory.

</details>

<details>
<summary>What is the working set of a loop?</summary>

All that it touches again and again. The smallest cache that has room for it decides how fast the loop can read.

</details>
