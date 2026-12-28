---
name: compiler-cache-oblivious
title: Cut in half until it fits, whatever the cache (cache-oblivious)
tags: [compilers, caches]
difficulty: Advanced
---

## Statement

To turn a matrix on its side, every number has to be read once and written once. Two plain loops do it, and for a large matrix they are slow: they go along the rows of one matrix, and so down the columns of the other. [Tiles](mlc-loop-tiling-interchange) help, if they have the right size. But which one is right depends on the cache, and a processor has three of them, each with another size.

There is an order that needs to know nothing about the cache. Cut the matrix in two across its longer side. Turn the first half in the same way, and then the second. The pieces get smaller and smaller, and at some point they fit into the smallest cache, and before that into the middle one, and before that into the large one. The program never notices when.

Write `halves(rows, cols)`, a generator that yields all places `(i, j)` of a table with so many rows and columns, in this order:

- A piece with a single place yields it.
- Any other piece is cut across its longer side: the rows if there are at least as many rows as columns, and the columns otherwise. With $n$ rows or columns, the first part gets $\lfloor n/2 \rfloor$ of them. The first part, the upper or left one, comes first.

These are given: `by_rows` and `by_tiles` yield the places in the usual orders, `transpose_trace` turns places into the addresses that are read and written, and `misses` counts how often a cache with `lines` lines of `width` numbers does not have what is asked for.

### Example

A matrix of 128 by 128 numbers, and four caches. Tiles of 8 are as good as possible in three of them and useless in the smallest one. Tiles of 32 need a larger cache. The halves are as good as the best tiles everywhere.

```python
n = 128
print("lines  by rows  tiles of 8  tiles of 32  halves")
for lines in (8, 32, 64, 256):
    orders = by_rows(n, n), by_tiles(n, n, 8), by_tiles(n, n, 32), halves(n, n)
    count = [misses(transpose_trace(p, n, n), lines, width=8) for p in orders]
    print("{:5} {:8} {:11} {:12} {:7}".format(lines, *count))
```

```text output
lines  by rows  tiles of 8  tiles of 32  halves
    8    18432       18432        18432    7680
   32    18432        4096        18432    4096
   64    18432        4096         4096    4096
  256     4096        4096         4096    4096
```

### Rules

- Every place comes exactly once. A table without rows or without columns has none.
- `halves` is a generator, and does not collect the places in a list.
- A table with one row and 100,000 columns works as well.

### Hints

<details>
<summary>Hint 1: a piece is four numbers</summary>

Where it begins, `top` and `left`, and how many rows and columns it has. An inner generator with these four calls itself for the two parts.

</details>

<details>
<summary>Hint 2: hand on what the parts yield</summary>

`yield from walk(…)` yields everything that another generator yields, one after the other.

</details>

## Theory

### Why it fits every cache

Look at the largest pieces that fit into the cache together with their mirror image. Within such a piece every line is fetched once. All larger pieces are only made of these. How large they are depends on the cache, and the order contains pieces of *all* sizes, so the right one is among them. Since the sides are halved, it is at most a factor of two too small.

For a cache that holds $M$ numbers in lines of $B$, the transposition of an $n \times n$ matrix needs about $2n^2 / B$ misses in this way. No order can do with fewer, because every line of both matrices has to be fetched once.

### What it costs

Every call of a function costs time, and cutting down to a single place needs as many calls as there are places. So real programs stop earlier, at pieces of 16 by 16 or so, and use two plain loops there. That size only has to be small enough for the smallest cache, and need not fit any of them well.

## Explanation

The two calls hand on the corners. All the rest is done by the order in which they come: after the upper half of a piece, the lower half of the same piece follows, and not something from far away. Neighbors in the matrix are neighbors in time.

This is called *cache-oblivious*: the program is good for a cache that it does not know. The same idea works for the product of matrices, for sorting (merge sort is nearly there by nature), and for search trees. Libraries such as FFTW cut their work in this way. For the product of matrices, tiles that are measured for one processor win by a little, and that is why OpenBLAS and others have a kernel for each kind.

With side lengths that are powers of two, real caches are worse than the one here. They can put a line only in a few places, and then all lines of a column fight for the same ones. That is why a matrix of 4096 by 4096 is often slower than one of 4100 by 4100.

## Afterwards

<details>
<summary>How can a program use every level of the cache well without knowing its size?</summary>

By cutting its work in two again and again. The pieces of all sizes occur, and among them are those that fit into each level.

</details>

<details>
<summary>What is the least number of cache misses for turning an n by n matrix on its side?</summary>

About $2n^2/B$, with $B$ numbers in a line: each line of both matrices is fetched once.

</details>
