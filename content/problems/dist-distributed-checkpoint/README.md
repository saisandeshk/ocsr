---
name: dist-distributed-checkpoint
title: Go on with another number of GPUs
tags: [distributed, checkpoints, sharding]
difficulty: Intermediate
---

## Statement

When the state of a model is spread over many GPUs, each one saves its own shard into a file of its own. That is fast, since all write at once. But after a failure, there may be fewer GPUs than before, or more. Then the files no longer fit: the new shards begin and end at other places.

One could load everything, put it together and cut it again. For a large model, no machine has the memory for this. Instead, every GPU works out which pieces of which files it needs, and reads only those.

`total` numbers were spread over `old` ranks in the way of [`partition_bounds`](research-zero-partition-bounds), and shall now be spread over `new` ranks in the same way. The starter brings `partition_bounds(total, N, rank)` along, which returns the range `(start, end)` of a rank.

Write two functions.

- `read_plan(total, old, new, rank)` returns what the new rank has to read, as a list of `(old_rank, start, stop)`. `start` and `stop` are places *in the file* of this old rank, `stop` not included.
- `load_shard(files, new, rank)` takes the list of the files, one array for each old rank, and returns the shard of the new rank as one array.

### Example

Ten numbers, saved by four GPUs and loaded by three. The second new GPU needs the end of one file and the beginning of another.

```python
files = [np.array(f) for f in ([0, 1, 2], [3, 4, 5], [6, 7], [8, 9])]
for rank in range(3):
    print(read_plan(10, 4, 3, rank), load_shard(files, 3, rank))
```

```text output
[(0, 0, 3), (1, 0, 1)] [0 1 2 3]
[(1, 1, 3), (2, 0, 1)] [4 5 6]
[(2, 1, 2), (3, 0, 2)] [7 8 9]
```

### Rules

- The pieces come in the order of the numbers, and none of them is empty. For each old rank, there is at most one.
- There can be more ranks than numbers, both before and after. A new rank without any numbers gets an empty list, and an empty array of the type of the files.
- The files are not changed, and the shard shares no memory with them.

### Hints

<details>
<summary>Hint 1: two ranges on one line</summary>

Draw the range of the new rank and the range of one old rank on the same line. Where does the common part begin, and where does it end? When is there none?

</details>

<details>
<summary>Hint 2: from the line to the file</summary>

The first number in the file of an old rank is not number 0 of the line. What do you have to take away?

</details>

## Theory

### The common part of two ranges

Two ranges $[a, b)$ and $[c, d)$ have in common

$$[\max(a, c),\ \min(b, d))$$

If the maximum is not smaller than the minimum, there is nothing. This one line replaces the many cases that one sees at first: inside, overlapping on the left, on the right, equal, apart.

### How much is read

All new ranks together read every number exactly once, no matter how the numbers were cut before. And a rank never needs more memory than its own shard. So resuming takes about as long as it took to save.

## Explanation

The simple way is to go through all old ranks and keep those with a common part. With thousands of files, one would compute the first and the last one directly, with [the owner of the first and the last number](research-zero-partition-bounds).

For real tensors with several axes, the same is done on every axis. The common part of two boxes is the common part of their ranges on each axis. This is how PyTorch's `torch.distributed.checkpoint` works. Next to the files, it writes a description of which file holds which box of which tensor, so that any other layout can be loaded later.

What must be saved along with the weights is more than one thinks: the state of the optimizer, the number of the step, the state of the learning rate, the place in the data, and the state of the random generators. Without the place in the data, training sees some examples twice and others never.

## Afterwards

<details>
<summary>What is the common part of the ranges [a, b) and [c, d)?</summary>

From the larger start to the smaller end. If the start is not below the end, there is none.

</details>

<details>
<summary>Why should a GPU not load the whole checkpoint and take its part of it?</summary>

The whole does not fit into its memory, and all GPUs would read everything. It is enough to read the pieces that overlap with its own range.

</details>

<details>
<summary>What has to be saved to go on with a training run, besides the weights?</summary>

The state of the optimizer, the number of the step, the place in the data and the state of the random generators.

</details>
