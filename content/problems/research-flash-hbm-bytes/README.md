---
name: research-flash-hbm-bytes
title: What attention carries through memory
tags: [attention, gpu, memory, papers]
difficulty: Intermediate
---

## Statement

Attention on a GPU is often slow not because of its arithmetic, but because of what it carries to and from the main memory of the GPU, its HBM. FlashAttention computes exactly the same result and carries less. How much less, and what decides it?

Take one head with $n$ tokens, where $Q$, $K$, $V$ and the output $O$ are $(n, d)$. Written as three steps, each of which is a kernel of its own, attention reads and writes:

| | reads | writes |
| --- | --- | --- |
| $S = QK^\top$ | $Q$, $K$ | $S$, which is $(n, n)$ |
| $P = \text{softmax}(S)$ | $S$ | $P$, which is $(n, n)$ |
| $O = PV$ | $P$, $V$ | $O$ |

FlashAttention goes over the queries in blocks of `block` rows. For each block it reads these rows of $Q$, then all of $K$ and all of $V$, piece by piece, and at the end it writes the rows of $O$. The scores of a piece are used at once and forgotten. They never leave the chip.

Write two functions that return bytes. A number has `itemsize` bytes.

- `standard_bytes(n, d, itemsize)`: what the three steps read and write together.
- `tiled_bytes(n, d, block, itemsize)`: what FlashAttention reads and writes.

### Example

1,024 tokens with 64 numbers each, in 16 bits. With small blocks, the tiled version carries more than the three steps.

```python
standard = standard_bytes(1024, 64, 2)
print(standard)
for block in (16, 32, 128, 1024):
    tiled = tiled_bytes(1024, 64, block, 2)
    print(block, tiled, round(standard / tiled, 1))
```

```text output
8912896
16 17039360 0.5
32 8650752 1.0
128 2359296 3.8
1024 524288 17.0
```

### Rules

- If `block` does not divide $n$, the last block of queries is smaller. It needs all of $K$ and $V$ as well.
- Both functions return an `int`.
- Nothing is found in a cache: every read is counted, also if the same rows were read before.

### Hints

<details>
<summary>Hint 1: a list and a sum</summary>

Go through the table line by line and add up the numbers of each matrix. Which of them appear twice?

</details>

<details>
<summary>Hint 2: what is read again and again?</summary>

Over the whole run, every row of $Q$ is read once and every row of $O$ is written once. How often is a row of $K$ read?

</details>

## Theory

### Which block matters

The three steps carry $4n^2 + 4nd$ numbers. With $n$ much larger than $d$, only the $4n^2$ counts: both large matrices are written once and read once.

The tiled version has $n / b$ blocks of queries and reads $2nd$ numbers for each, so for long texts it carries about $2n^2 d / b$. The ratio of the two is

$$\frac{4n^2}{2n^2 d / b} = \frac{2b}{d}$$

So it pays off as soon as a block has more than $d / 2$ rows, and it gets better with every row more. The size of the pieces in which $K$ and $V$ come does not appear at all. It decides how much room is needed on the chip, but each piece is read either way.

### What limits the block

A block needs its place on the chip for its whole run: $b \cdot d$ numbers of $Q$ and as many of the output. With room for $M$ numbers, $b$ can be about $M / d$. Put into the formula, the traffic is about $n^2 d^2 / M$. This is the result in the FlashAttention paper (Dao and others, 2022), and the authors show that no exact method can do better for every size of $M$.

## Explanation

The first function is a sum over the table, and the second one has one factor that often goes wrong: the number of blocks, rounded up. The queries themselves are not rounded, because the last block reads only the rows that there are.

Measured, the gain is larger than this count says. The pieces of $K$ and $V$ are read again by the next block, and many are still in the cache of the chip. Training adds more: the backward pass of the three steps needs $P$ again and has to keep it, while FlashAttention computes it a second time from $Q$ and $K$. For GPT-2 medium on an A100, the paper reports 40.3 GB with the usual way and 4.4 GB with FlashAttention, although the latter does 13% more arithmetic, and it ran almost six times faster.

## Afterwards

<details>
<summary>What does FlashAttention save, arithmetic or memory traffic?</summary>

Memory traffic. The result is the same, and the arithmetic even grows a little. The large matrices of scores and weights never leave the chip.

</details>

<details>
<summary>In FlashAttention, what happens to the memory traffic if the blocks of queries get twice as large?</summary>

It halves, almost. All keys and values are read once for each block of queries, and there are half as many blocks.

</details>

<details>
<summary>What does the memory traffic of ordinary attention grow with?</summary>

With the square of the number of tokens, since the matrices of scores and weights are written and read again.

</details>
