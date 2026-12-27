---
name: research-zero-partition-bounds
title: Who keeps which piece
tags: [distributed, sharding, zero]
difficulty: Beginner
---

## Statement

When the numbers of a large model are spread over several GPUs, each GPU has to know which range is its own, and which GPU has a given number. Nobody wants to store or send a table for this. A few lines of arithmetic have to give the same answer everywhere.

Spread `total` numbers over $N$ ranks. Each gets one range without gaps, in the order of the ranks. If the division leaves a rest of $e$ numbers, the first $e$ ranks get one number more than the others.

Write two functions.

- `partition_bounds(total, N, rank)` returns the range of a rank as the pair `(start, end)`, with `end` not included.
- `owner_of(index, total, N)` returns the rank that has the number at `index`.

Both work without a loop.

### Example

Ten numbers on four ranks: 3, 3, 2 and 2.

```python
print([partition_bounds(10, 4, rank) for rank in range(4)])
print([owner_of(i, 10, 4) for i in range(10)])
```

```text output
[(0, 3), (3, 6), (6, 8), (8, 10)]
[0, 0, 0, 1, 1, 1, 2, 2, 3, 3]
```

### Rules

- `N` is at least 1, `rank` lies between 0 and $N - 1$, and `index` between 0 and `total` $- 1$.
- There can be more ranks than numbers. Those that get nothing have a range with `start == end`.
- `total` can be many billions, so both functions have to compute the answer and not go through the numbers or the ranks. All results are of type `int`.

### Hints

<details>
<summary>Hint 1: how much lies before a rank?</summary>

Every rank before it has at least `total // N` numbers. And how many of them have one more?

</details>

<details>
<summary>Hint 2: two regions</summary>

The ranks with one number more fill the first part of the numbers. How long is this part? For an index inside it, and for one behind it, the owner is a division each.

</details>

## Theory

### The start of a range

Let $q$ be `total // N` and $e$ the rest. A rank $r$ has $r$ ranks before it. Each has $q$ numbers, and those among them with a number below $e$ have one more. There are $\min(r, e)$ of these. So the range begins at

$$r \cdot q + \min(r, e)$$

and it ends where the range of the next rank begins. Writing the end like this, and not as a second formula, makes gaps and overlaps impossible.

### Why not all the same size and a shorter last one?

With ranges of `ceil(total / N)` numbers, the last ranks can get much less or nothing: 10 numbers on 6 ranks would be 2, 2, 2, 2, 2, 0. All ranks wait for the slowest one, so the largest range counts, and it is the same in both ways. But the memory is spread more evenly here. The other way has a merit too: all pieces can be [padded to one size](research-fsdp-padded-numel), and collectives like pieces of one size.

## Explanation

`np.array_split` cuts an array by the same rule. It builds real pieces, though, and with 70 billion numbers that is no way to find out where a range begins.

In `owner_of`, the first $e \cdot (q + 1)$ numbers belong to the ranks with one more. Behind this border, one counts on from rank $e$ with ranges of $q$. If $q$ is 0, there are more ranks than numbers, and every index lies in the first region. So the division by $q$ never happens with 0.

## Afterwards

<details>
<summary>100 numbers on 8 ranks. What sizes do the ranges have?</summary>

$100 = 8 \cdot 12 + 4$, so four ranks have 13 numbers and four have 12.

</details>

<details>
<summary>Why does one compute the ranges of all GPUs with a formula instead of storing them in a table?</summary>

Every GPU can work out the ranges of all others by itself, and they always agree. Nothing has to be sent or kept.

</details>
