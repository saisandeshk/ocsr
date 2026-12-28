---
name: mlc-loop-tiling-interchange
title: The same sum, with the loops in another order
tags: [performance, caches]
difficulty: Advanced
---

## Statement

The product of two $n \times n$ matrices is three loops around one line:

$$C_{ij} \mathrel{+}= A_{ik} \cdot B_{kj}$$

The loops may stand in any order. The result is the same, and the time differs by a factor of ten. The reason is the cache. The memory delivers whole *lines* of, say, 8 neighboring numbers. Whoever goes along a row uses all 8. Whoever goes down a column uses one of each line, and by the time the next one is needed, the line is gone.

There is a second way to use a line again before it goes: cut the matrices into square *tiles*, and finish the work on some tiles before the next ones are touched.

You will count what both are worth, without any clock. Write

- `trace(n, order, tile=None)`: a generator of all accesses, for the loops in the given order, such as `"ijk"`, where the first letter is the outermost loop. For each step of the innermost loop it yields three addresses: those of $A_{ik}$, $B_{kj}$ and $C_{ij}$. The three matrices lie one after the other in the memory, row by row, so $A_{ik}$ is at $i n + k$, $B_{kj}$ at $n^2 + k n + j$ and $C_{ij}$ at $2n^2 + i n + j$.
- With a number for `tile`, there are six loops. The outer three go from tile to tile, in steps of `tile`. The inner three go through the numbers of one tile. Both have the given order.
- `misses(addresses, lines, width)`: how many of these accesses do not find their line in a cache that holds `lines` lines of `width` numbers. An address belongs to the line `address // width`. If the cache is full, the line that was not used for the longest time goes.

### Example

```python
for order, tile in (("ijk", None), ("jki", None), ("ikj", None), ("ikj", 8)):
    count = misses(trace(64, order, tile), lines=32, width=8)
    print(order, tile, count, f"{count / (3 * 64**3):.1%}")
print(list(trace(3, "ijk", 2))[12:15])
```

```text output
ijk None 295424 37.6%
jki None 528384 67.2%
ikj None 33792 4.3%
ikj 8 8704 1.1%
[3, 9, 21]
```

The third order asks the memory 16 times less often than the second one, for the same product. Tiles of 8 by 8 make it four times less again.

The last line is the fifth step for matrices of 3 by 3 in tiles of 2 by 2. The four steps before it had $i = 0$, with $j$ and $k$ below 2. Now it is $i = 1$, $j = 0$ and $k = 0$.

### Rules

- If `tile` does not divide $n$, the last tile on each side is smaller.
- `trace` is a generator: it must not build a list of all $3n^3$ addresses.
- An access to a line that is in the cache makes it the most recently used one. The cache is empty at the start.

### Hints

<details>
<summary>Hint 1: loops in any order</summary>

`itertools.product(range(n), repeat=3)` runs through three loops, the last one the fastest. `dict(zip(order, values))` says which value belongs to which letter.

</details>

<details>
<summary>Hint 2: the loops inside a tile</summary>

The outer loops give three starts, from `range(0, n, tile)`. The inner loops go through `range(start, min(start + tile, n))`, one for each start, and `itertools.product` takes three different ranges as well. Without a tile, take one that is as large as the matrix.

</details>

<details>
<summary>Hint 3: which line was not used for the longest time?</summary>

A dictionary remembers the order in which its keys were put in. If each used line is taken out and put in again, the oldest one stands at the front: `next(iter(cache))`.

</details>

## Theory

### Look at the innermost loop

For each order, ask how the address moves when the innermost counter goes one step further:

| innermost | $A_{ik}$ | $B_{kj}$ | $C_{ij}$ |
| --- | --- | --- | --- |
| `k` (orders `ijk`, `jik`) | 1 | $n$ | 0 |
| `i` (orders `jki`, `kji`) | $n$ | 0 | $n$ |
| `j` (orders `ikj`, `kij`) | 0 | 1 | 1 |

A step of 0 costs nothing, a step of 1 costs a miss every 8 accesses, and a step of $n$ costs one each time, if the cache cannot hold a whole column of lines. So `ikj` has two cheap accesses and one free one, and `jki` has two expensive ones.

### How large should a tile be?

For `ikj`, all of `B` is read again for each new $i$. If `B` does not fit into the cache, each of these passes costs $n^2/8$ misses. With tiles, three pieces of $t \times t$ numbers are used together: one of each matrix. As long as they fit into the cache side by side, each of their lines is fetched once and used $t$ times.

So $3t^2$ should be no more than the $M$ numbers that the cache holds, $t \approx \sqrt{M/3}$. Here $M = 32 \cdot 8 = 256$, which gives 9. For the 64 by 64 matrices of the example:

| tile | misses |
| --- | --- |
| 4 | 2.1% |
| 8 | 1.1% |
| 16 | 4.7% |

Too small a tile wastes room. Too large a one throws out its own lines before they are used again, and all is as bad as before.

## Explanation

The trace says what the program does, and the cache says what that costs. Kept apart like this, both can be changed: another order, other tiles, another width of the lines.

Real caches are not quite like this one. They cannot put every line in every place, they have several levels, and they guess what will be needed next, which makes steps of 1 even cheaper. The ranking of the four rows stays the same.

In NumPy, `A @ B` calls a library that does all of this: a good order, tiles for each level of the cache, and [blocks that stay in the registers](mlc-register-blocking-intensity). That is why no loop of your own comes close to it.

## Afterwards

<details>
<summary>Why does the order of the loops change the speed of a matrix product, but not its result?</summary>

The same products are added up in another order. What changes is which addresses follow each other: along a row, a line of the cache is used completely, and down a column only one number of it.

</details>

<details>
<summary>Which of the three loops should be the innermost one if the matrices lie row by row?</summary>

`j`: then B and C are read along their rows, and A stands still.

</details>

<details>
<summary>How large may a tile be, and what happens if it is larger?</summary>

One tile of each of the three matrices has to fit into the cache at the same time, so its side is about the square root of a third of the cache. A larger one throws out its own lines before they are used again.

</details>
