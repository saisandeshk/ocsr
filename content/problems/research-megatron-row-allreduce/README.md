---
name: research-megatron-row-allreduce
title: Columns, then rows, and only one exchange
tags: [distributed, tensor-parallelism, papers]
difficulty: Intermediate
---

## Statement

[Cut by columns](research-megatron-column-shard), each GPU has some columns of the result. The feed-forward block of a Transformer has two matrices with a ReLU between them:

$$Y = \text{relu}(X A)\, B$$

One could put the parts together after $A$ and cut again for $B$. There is a better way. If GPU $r$ has only some columns $H_r$ of the middle, it needs only the rows of $B$ that belong to them, $B_r$. What it then has is not a part of $Y$, but a *partial sum* for all of $Y$:

$$\big[\,H_0 \mid H_1\,\big] \begin{bmatrix} B_0 \\ B_1 \end{bmatrix} = H_0 B_0 + H_1 B_1$$

So the GPUs talk to each other only once, at the end, when they add these up.

`X` is $(n, d)$, `A` is $(d, m)$ and `B` is $(m, d)$, and $m$ can be divided by the number of GPUs. Write three functions.

- `row_shard(B, world)` returns a list with the rows of each GPU, $(m / \text{world}, d)$, in order.
- `allreduce_sum(parts)` returns the sum of a list of arrays of the same shape. This is the only function in which numbers of different GPUs meet.
- `parallel_mlp(X, A_shards, B_shards)` returns $Y$, $(n, d)$. `A_shards` are the columns of $A$ and `B_shards` the rows of $B$, a part for each GPU. Every GPU gets the whole `X`.

### Example

The two partial sums look like nothing in particular. Their sum is the result.

```python
X = np.array([[1.0, -1.0]])
A = np.array([[1.0, 2.0, 3.0, 4.0], [0.0, 5.0, 0.0, 1.0]])
B = np.array([[1.0, 0.0], [1.0, 1.0], [0.0, 1.0], [2.0, 2.0]])
A_shards, B_shards = [A[:, :2], A[:, 2:]], row_shard(B, 2)
for A_r, B_r in zip(A_shards, B_shards):
    print("partial", parallel_mlp(X, [A_r], [B_r]).tolist())
print(parallel_mlp(X, A_shards, B_shards).tolist())
print((np.maximum(X @ A, 0) @ B).tolist())
```

```text output
partial [[1.0, 0.0]]
partial [[6.0, 9.0]]
[[7.0, 9.0]]
[[7.0, 9.0]]
```

### Rules

- The number of GPUs can be 1.
- Nothing that is passed in gets changed, also not the first array of `parts`.

### Hints

<details>
<summary>Hint 1: one GPU</summary>

Write down what a single GPU does with `X`, its columns of $A$ and its rows of $B$. Which shapes come out, and do they depend on the number of GPUs?

</details>

<details>
<summary>Hint 2: where may the ReLU stand?</summary>

It treats every number by itself. So a GPU can use it on its own columns, without knowing the others.

</details>

## Theory

### Why columns first

After the cut by columns, every number of the middle exists on exactly one GPU and is finished. The ReLU can be applied to it at once.

Take the rows first and the columns second. Then the middle would consist of partial sums, and $\text{relu}(a) + \text{relu}(b)$ is not $\text{relu}(a + b)$: with $a = 3$ and $b = -2$, it is 3 instead of 1. One would have to add up before the ReLU, and the middle is the widest place of the block, usually four times wider than its ends.

### What travels

In the good order, the sum at the end has the shape of $Y$, $(n, d)$. It does not depend on the number of GPUs. But the arithmetic of each GPU shrinks with more of them, so at some point the exchange takes longer than the work. This is why tensor parallelism is mostly used inside one machine, where the GPUs have fast links to each other.

In the backward pass, the pattern is turned around. The sum at the end needs nothing, and at the start [the gradient of X is summed](research-megatron-column-shard).

## Explanation

`sum(parts)` in Python starts with `0 + parts[0]`, which makes a new array. A loop with `total = parts[0]` and `total += part` would change the first part.

If $B$ has a bias, it must be added after the sum and not on each GPU. Otherwise the result contains it as many times as there are GPUs. This is a well-known mistake, and with one GPU nothing shows.

Attention follows the same plan: queries, keys and values are cut by columns, each GPU computes its heads, and the matrix at the end is cut by rows. So a whole Transformer layer needs two exchanges, one for attention and one for the feed-forward block. That is the layout of the Megatron-LM paper (Shoeybi and others, 2019).

## Afterwards

<details>
<summary>A GPU has some rows of B and the matching columns of the input. What does it get from their product?</summary>

A partial sum for the whole result. All GPUs have to add up theirs.

</details>

<details>
<summary>Why does one cut the first matrix of a feed-forward block by columns and the second one by rows, and not the other way round?</summary>

After the cut by columns, the middle is finished, and each GPU can apply the activation function to its part. After a cut by rows, one would have to add up first, since the ReLU of a sum is not the sum of the ReLUs.

</details>

<details>
<summary>A layer with a bias is cut by rows, and with 4 GPUs its output is wrong. What do you suspect?</summary>

Each GPU added the bias to its partial sum, so it is in the result four times. It has to be added after the sum.

</details>
