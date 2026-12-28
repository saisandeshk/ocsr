---
name: research-megatron-column-shard
title: Each GPU computes some of the outputs
tags: [distributed, tensor-parallelism, papers]
difficulty: Intermediate
---

## Statement

A matrix that is too large for one GPU can be cut, so that each GPU does a part of the same product. This is *tensor parallelism*, as in Megatron-LM. In $Y = XW$, column $j$ of $Y$ needs only column $j$ of $W$. So if each GPU gets some columns of $W$, it can compute the same columns of $Y$ alone, from the whole $X$, without asking anyone.

$$X\,\big[\,W_0 \mid W_1\,\big] = \big[\,X W_0 \mid X W_1\,\big]$$

On the way back, it is different. All parts of $Y$ came from the same $X$, so its gradient is a sum over all GPUs.

`X` is $(n, d_\text{in})$ and `W` is $(d_\text{in}, d_\text{out})$, where $d_\text{out}$ can be divided by the number of GPUs, `world`. Write three functions.

- `column_shard(W, world)` returns a list with the part of each GPU, $(d_\text{in}, d_\text{out} / \text{world})$, in the order of the columns.
- `column_forward(X, shards)` returns a list with the part of $Y$ that each GPU computes.
- `column_backward(X, shards, grads)` takes a list with the gradient of the loss for each part of $Y$. It returns the pair `(shard_grads, X_grad)`: a list with the gradient of each shard of $W$, and the gradient of $X$, for which the GPUs have to add up what they have.

### Example

Two GPUs with two columns each. Side by side, their results are the whole product.

```python
X = np.array([[1.0, 2.0]])
W = np.array([[1.0, 2.0, 3.0, 4.0], [10.0, 20.0, 30.0, 40.0]])
shards = column_shard(W, 2)
parts = column_forward(X, shards)
print([p.tolist() for p in parts], (X @ W).tolist())
_, X_grad = column_backward(X, shards, [np.ones((1, 2)), np.ones((1, 2))])
print(X_grad.tolist(), W.sum(axis=1).tolist())
```

```text output
[[[21.0, 42.0]], [[63.0, 84.0]]] [[21.0, 42.0, 63.0, 84.0]]
[[10.0, 100.0]] [10.0, 100.0]
```

### Rules

- For $Y = XW$ with the gradient $G$ of the loss for $Y$, the gradients are $X^\top G$ for $W$ and $G W^\top$ for $X$.
- `world` can be 1. Then the only shard is the whole matrix.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: which axis?</summary>

The rows of `W` belong to the inputs and the columns to the outputs. `np.split(W, world, axis=...)` cuts into equal parts.

</details>

<details>
<summary>Hint 2: the way back on one GPU</summary>

Each GPU has a complete small product, $Y_r = X W_r$. Write down its two gradients. One of them has the shape of $W_r$, which no other GPU has. The other has the shape of $X$, which all have.

</details>

## Theory

### Why the gradient of X is a sum

Write the gradient $G$ in the same parts as $Y$. Then

$$G W^\top = \big[\,G_0 \mid G_1\,\big] \begin{bmatrix} W_0^\top \\ W_1^\top \end{bmatrix} = G_0 W_0^\top + G_1 W_1^\top$$

Each GPU can compute one of the terms. If it passed on only its own, the layers before would learn as if the other outputs did not exist. This sum is an [all-reduce](dist-all-reduce) in the backward pass, at the place where the forward pass had nothing to do.

It is a pattern: what is copied on the way forward has to be summed on the way back, and the other way round. Here $X$ was copied to all GPUs.

## Explanation

Memory and arithmetic both fall by the number of GPUs, since every GPU has only its columns. What does not fall is $X$: each GPU needs all of it.

Whether the parts of $Y$ are ever put side by side is left open on purpose. If the next step treats each number by itself, such as an activation function, every GPU can go on with its own part. How to use this is [the next problem](research-megatron-row-allreduce).

PyTorch's own `Linear` stores the transposed matrix, $(d_\text{out}, d_\text{in})$. There, cutting the outputs means cutting the first axis. Before one cuts any weights, one should know in which way they lie.

Attention is split in the same way: the columns of the matrices for queries, keys and values are cut along whole heads, so that each GPU computes some of the heads.

## Afterwards

<details>
<summary>Y = XW, and each GPU gets some columns of W. What can it compute without the others?</summary>

The same columns of $Y$, completely.

</details>

<details>
<summary>And what is needed from the others in the backward pass?</summary>

The gradient of $X$ is the sum of what all GPUs have, because all parts of $Y$ came from the same $X$.

</details>
