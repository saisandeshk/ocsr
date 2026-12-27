---
name: mlc-register-blocking-intensity
title: How much fits into the registers?
tags: [performance, hardware]
difficulty: Advanced
---

## Statement

The heart of a fast matrix product is a tiny loop. It keeps a small block of the result in the registers of the processor and adds one product after the other to it, and the block never goes to the memory in between. The registers are vectors: each one holds, say, 8 numbers, and one instruction works on all of them.

Let the block be $v$ vectors high and $n$ columns wide. In each step, the loop

- loads $v$ vectors, a piece of a column of $A$,
- loads $n$ single numbers of a row of $B$, one after the other, each spread over a whole register,
- does $v \cdot n$ vector operations: each vector times each number, added to its place in the block.

A larger block does more work for each load. But registers are few: the block needs $v \cdot n$ of them, the piece of the column $v$, and the number of $B$ that is being multiplied needs 1. Write

- `registers(v, n)`: how many registers this takes.
- `work_per_load(v, n)`: the vector operations per load, $\frac{v\,n}{v + n}$.
- `best_block(count, delay)`: the pair $(v, n)$ with the most work per load among those that fit into `count` registers *and* have at least `delay` vectors in the block, $v \cdot n \ge \text{delay}$. Of several equally good ones, take the one with the smallest $v$. If none is possible, raise a `ValueError`.

### Example

A processor with 16 registers for 8 numbers each (AVX2), and one with 32 registers for 16 numbers (AVX-512).

```python
for count, lanes, delay in ((16, 8, 10), (32, 16, 8)):
    v, n = best_block(count, delay)
    print(f"{v * lanes} x {n}", registers(v, n), round(work_per_load(v, n), 2))
```

```text output
24 x 4 16 1.71
80 x 5 31 2.5
```

A block of 24 by 4 is what the library Eigen uses for the first processor.

### Rules

- $v$ and $n$ are at least 1.
- `delay` is explained below. For this task, it is a number that the block has to reach.

### Hints

<details>
<summary>Hint 1: few candidates</summary>

Neither $v$ nor $n$ can be larger than the number of registers. Trying all pairs takes no time.

</details>

<details>
<summary>Hint 2: the best, and the first of the best</summary>

`max` with a `key` returns the first of several equally good ones. In which order do the candidates have to come?

</details>

## Theory

### Why more work per load?

Such a processor can start two vector operations and two loads per cycle. With a block of a single vector, each operation needs two loads, and the arithmetic waits half of the time. From a work per load of 1 on, the loads keep up. Every bit more is a reserve for the moments when a number does not lie in the fastest cache.

For a square block, $\frac{v n}{v + n} = \frac v2$: the work grows with the side of the block. That is the same law as for [tiles in a cache](mlc-loop-tiling-interchange), one floor further down. The registers are the smallest and fastest memory of all.

### Why at least `delay` vectors?

An addition takes 4 or 5 cycles until its result is ready. The next product for the *same* place of the block has to wait for it. If the processor can start 2 operations per cycle and each takes 5, then 10 are under way at any time, and each needs a place of its own. A block with fewer vectors waits for itself.

## Explanation

The search tries everything. That is fine for a decision that is made once per processor.

The block is not symmetric in $v$ and $n$: a column more costs $v$ registers, and a vector more costs $n + 1$. So 3 vectors by 4 columns fit into 16 registers, and 4 by 3 do not.

For 32 registers, libraries use 3 vectors by 8 columns, or 2 by 12. In this model, they do a bit less work per load. They have other advantages that the model does not know, for instance in how the columns of $A$ lie in the cache lines. A model tells you where to look. The last decision is a measurement.

## Afterwards

<details>
<summary>What does a register block do for a matrix product?</summary>

It keeps a small part of the result in the registers while many products are added to it. Each number that is loaded is used in several operations, and the result does not go to the memory each time.

</details>

<details>
<summary>Why does the block need a certain number of vectors?</summary>

An addition takes several cycles. While it is under way, the processor needs other places of the block to work on, or it waits.

</details>
