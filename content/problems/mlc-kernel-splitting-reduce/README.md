---
name: mlc-kernel-splitting-reduce
title: A sum as a tree, with less waiting and less error
tags: [compilers, gpu, numerics]
difficulty: Intermediate
---

## Statement

A GPU has thousands of threads, and a sum is bad news for them: each addition waits for the one before. The way out is to cut the numbers into blocks. One thread adds up one block, all threads at the same time, and what is left is one number for each block. Then the same again, until a single number is left. Each round is a *launch* of the kernel. With blocks of 128, a million numbers need three launches, and no thread adds more than 128 numbers in any of them.

Write `tree_sum(x, block)`. `x` is $(N,)$. It returns the pair of the sum, a `float32`, and the number of launches.

- In each launch, the numbers are cut into blocks of `block` neighbors. The last one may be shorter.
- Inside of a block, the numbers are added one after another, in `float32`: the second to the first, the third to that, and so on. All blocks work side by side.
- The sums of the blocks, in their order, are the numbers of the next launch.

### Example

Ten million times 0.1. The sum should be a million. `chain_sum` adds one number after the other, and it is off by more than 8%.

```python
x = np.full(10_000_000, 0.1, dtype=np.float32)
print("chain", chain_sum(x))
for block in (2, 128, 1024):
    total, launches = tree_sum(x, block)
    print(block, total, launches)
```

```text output
chain 1.087937e+06
2 1e+06 24
128 1.000003e+06 4
1024 999986.0 3
```

### Rules

- One number needs no launch. Without numbers, the sum is 0, and there is no launch either.
- `block` is at least 2.
- Python may loop over the places in a block, but not over the blocks: a sum of ten million numbers with blocks of 128 takes less than a second.
- Do not use `sum` for the blocks: it adds in an order of its own.
- `x` is not changed.

### Hints

<details>
<summary>Hint 1: threads side by side</summary>

As a table with one block in each row, the first numbers of all blocks are a column. What do all threads do at the same time, when they add their second number?

</details>

<details>
<summary>Hint 2: the short block</summary>

A table needs full rows. Zeros at the end change no sum.

</details>

## Theory

### Where the error of the chain comes from

A `float32` has 24 binary digits. Near a million, two neighboring numbers are 1/16 apart. If the running total is that large, 0.1 can only be added as 0.125 or as 0.0625, and the same rounding happens millions of times in the same direction. The larger the total is, compared with what is added to it, the more of each addition gets lost.

### Why the tree does better

In a tree, a number is never added to a total that is much larger than itself: inside of a block, the total has grown by 128 numbers at most, and the next launch adds sums that are all about equally large. Each number goes through at most `block` additions per launch. For blocks of two and $N$ numbers, that makes $\log_2 N$ roundings on its way, instead of up to $N$. For ten million numbers, this is 24.

Small blocks give the smallest error, and need the most launches. Large ones need few launches, and their inner chains get longer.

## Explanation

The loop runs over the columns of the table, and each step is one addition in every thread. That is how the kernel looks to a compiler: a reduction over a long axis is split into several launches, because one launch with a thread for every number would only pass numbers around.

NumPy knows about the error. `np.sum` cuts along the last axis into halves until about a hundred numbers are left, which is called *pairwise summation*. That is why it gives nearly the right answer here, while `np.cumsum` has to give all totals on the way and adds one after another. PyTorch's `sum` splits as well.

On the GPU the order has a price that surprises many people: with another block size, or another number of GPUs, the last digits of the loss are different. Both answers are right within rounding.

## Afterwards

<details>
<summary>Why is a sum in float32 bad if one adds a million numbers one after the other?</summary>

The running total becomes much larger than each number, and most digits of the number get lost when it is added. The same rounding happens again and again.

</details>

<details>
<summary>How does a GPU add up a million numbers with thousands of threads?</summary>

In several launches. In each one, every thread adds a block of neighbors, and the sums are the numbers for the next launch. With blocks of 128, three launches are enough.

</details>

<details>
<summary>Why can the same sum have other last digits on another machine?</summary>

Each addition is rounded, so the result depends on the order. Another size of the blocks is another order.

</details>
