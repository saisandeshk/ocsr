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

You will count it, without any clock. Write

- `trace(n, order)`: a generator of all accesses, for the loops in the given order, such as `"ijk"`, where the first letter is the outermost loop. For each step of the innermost loop it yields three addresses: those of $A_{ik}$, $B_{kj}$ and $C_{ij}$. The three matrices lie one after the other in the memory, row by row, so $A_{ik}$ is at $i n + k$, $B_{kj}$ at $n^2 + k n + j$ and $C_{ij}$ at $2n^2 + i n + j$.
- `misses(addresses, lines, width)`: how many of these accesses do not find their line in a cache that holds `lines` lines of `width` numbers. An address belongs to the line `address // width`. If the cache is full, the line that was not used for the longest time goes.

### Example

```python
for order in ("ijk", "jki", "ikj"):
    count = misses(trace(32, order), lines=32, width=8)
    print(order, count, f"{count / (3 * 32**3):.1%}")
```

```text output
ijk 33024 33.6%
jki 66560 67.7%
ikj 4352 4.4%
```

The last order asks the memory 15 times less often than the second one, for the same product.

### Rules

- An access to a line that is in the cache makes it the most recently used one.
- `trace` is a generator: it must not build a list of all $3n^3$ addresses.
- The cache is empty at the start.

### Hints

<details>
<summary>Hint 1: loops in any order</summary>

`itertools.product(range(n), repeat=3)` runs through three loops, the last one the fastest. `dict(zip(order, values))` says which value belongs to which letter.

</details>

<details>
<summary>Hint 2: which line was not used for the longest time?</summary>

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

### And if even the good order does not fit?

For `ikj`, all of `B` is read again for each new $i$. If `B` does not fit into the cache, each of these passes costs $n^2/8$ misses. Then one cuts the matrices into *tiles* that do fit, and works on one tile after the other. With three tiles of the size $t \times t$ in a cache for $M$ numbers, $t \approx \sqrt{M/3}$, and the misses fall by another factor of about $t$.

## Explanation

The trace says what the program does, and the cache says what that costs. Kept apart like this, both can be changed: other orders, tiles, another width of the lines.

Real caches are not quite like this one. They cannot put every line in every place, they have several levels, and they guess what will be needed next, which makes steps of 1 even cheaper. The order of the results stays the same.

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
