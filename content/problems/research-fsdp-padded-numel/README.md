---
name: research-fsdp-padded-numel
title: One flat row, cut into equal parts
tags: [distributed, sharding, pytorch, papers]
difficulty: Beginner
---

## Statement

A layer has several tensors with different shapes: a matrix, a row of biases, the scale of a norm. To spread it over $N$ GPUs, one could cut each tensor by itself. PyTorch's FSDP does something simpler. It lays all numbers of the layer into one long row, fills it up with zeros until it can be divided by $N$, and cuts it into $N$ *shards* of the same length. Where a cut falls, in the middle of a matrix or between two tensors, does not matter to it.

To compute with the layer, a GPU collects all shards and puts the tensors together again.

Write two functions.

- `flatten_and_shard(tensors, world)` takes a list of arrays of any shapes and returns the shards as an array of the shape $(N, s)$, where row $r$ belongs to GPU $r$. $N$ is `world`, and $s$ is as small as possible.
- `rebuild(shards, shapes)` takes such an array and the list of the shapes, and returns the list of the tensors.

### Example

A 2 × 3 matrix and two biases make 8 numbers. For 3 GPUs, one zero is added.

```python
weight, bias = np.array([[1.0, 2.0, 3.0], [4.0, 5.0, 6.0]]), np.array([70.0, 80.0])
shards = flatten_and_shard([weight, bias], 3)
print(shards)
print([t.tolist() for t in rebuild(shards, [(2, 3), (2,)])])
```

```text output
[[ 1.  2.  3.]
 [ 4.  5.  6.]
 [70. 80.  0.]]
[[[1.0, 2.0, 3.0], [4.0, 5.0, 6.0]], [70.0, 80.0]]
```

### Rules

- The tensors come in the order of the list, and each one row by row, as `ravel` does it.
- There is at least one number. A tensor may be a single number, with the shape `()`.
- There can be more GPUs than numbers. Then some shards consist of zeros only.
- The shards have the type of the first tensor. All tensors have the same.
- The tensors that go in are not changed.

### Hints

<details>
<summary>Hint 1: how long is the row?</summary>

It has to have at least as many places as there are numbers, and a multiple of $N$. How large is one shard, then?

</details>

<details>
<summary>Hint 2: taking apart</summary>

Walk along the flat row with a position. Each shape says how many numbers belong to its tensor. What is left at the end is padding, and nobody looks at it.

</details>

## Theory

### Why any cut will do

Three things happen to shards: they are collected into the whole layer, gradients of the same places are added up, and Adam updates each number from its own gradient and state. None of these mixes one place with another. So a shard need not know what its numbers mean. The matrix product, which does mix them, only ever sees the layer after it has been put together.

[Tensor parallelism](research-megatron-column-shard) is different. There, each GPU computes with its part alone, and the cut has to follow the rows or columns.

### What the padding costs

At most $N - 1$ numbers for each group, so next to nothing for a layer with millions of weights. It buys shards of one size, and the operations between GPUs work best, or only, with pieces of one size.

## Explanation

`np.zeros((world, s))` and a copy into its flat view would do as well as concatenating with zeros. In both cases the shape $(N, s)$ comes for free, since a flat row that is read in rows of $s$ is exactly the cut.

`math.prod(shape)` gives 1 for the shape `()`, as it should. `np.prod` gives a float for an empty shape, which then cannot be used for slicing.

FSDP makes one such row for each *unit*, usually a block of a transformer. All of a unit is collected and freed together. If the whole model were one row, the whole model would have to be collected at once, and nothing would be saved. The newer version, FSDP2, gave up the flat row and cuts each tensor along its first axis, which makes it easier to save the shards and to load them into another number of GPUs.

## Afterwards

<details>
<summary>Why may FSDP cut a weight matrix anywhere, without regard to rows and columns?</summary>

Shards are only collected, added and updated number by number. For the matrix product, the whole matrix is put together first.

</details>

<details>
<summary>What is the padding at the end of FSDP's flat row for?</summary>

It makes the length a multiple of the number of GPUs, so that all shards have the same size.

</details>
