---
name: research-residual-stack
title: A deep network made of short paths
tags: [deep-learning, residual-networks, linear-algebra]
difficulty: Intermediate
---

## Statement

In 2015, networks of 152 layers suddenly trained without trouble. The change was tiny: each block adds its result to its input, instead of replacing it.

$$h \leftarrow h + f(h)$$

So a signal can go *through* each block or *around* it. With 50 blocks, that makes $2^{50}$ paths from the input to the output. Which of them matter?

Write two functions.

`run(x, blocks)` sends `x` through all blocks in order. `blocks` is a list of functions that take an array and return one of the same shape. Return the result.

`by_length(x, matrices)` is for blocks that only multiply, $f_l(h) = A_l h$. `x` is $(D,)$ and each of the $L$ matrices is $(D, D)$. Sort the paths by how many blocks they go through. Return an array of shape $(L + 1, D)$, whose row $k$ is the sum of what arrives through all paths with exactly $k$ blocks. All rows together add up to the result of `run`.

### Example

Two blocks that multiply by 2 and by 3. There are four paths: around both, 1, through one of them, $2 + 3$, and through both, 6. Then 50 blocks with small random matrices: what goes through more than a handful of blocks hardly counts.

```python
two = [np.array([[2.0]]), np.array([[3.0]])]
one = np.array([1.0])
print(run(one, [lambda h: 2 * h, lambda h: 3 * h]), by_length(one, two)[:, 0])
rng = np.random.default_rng(0)
matrices = [rng.normal(size=(100, 100)) * 0.01 for _ in range(50)]
paths = by_length(rng.normal(size=100), matrices)
print(paths.shape, np.linalg.norm(paths, axis=1)[:7].round(2))
```

```text output
[12.] [1. 5. 6.]
(51, 100) [10.63  6.38  3.38  1.72  0.54  0.15  0.04]
```

### Rules

- With no blocks at all, `run` returns the values of `x`, and `by_length` one row with them.
- The time of `by_length` may grow with $L^2$, but not with $2^L$. The tests use up to 60 blocks.
- Nothing that is passed in gets changed, even if a block returns the array that it was given.

### Hints

<details>
<summary>Hint 1: one block more</summary>

You know what arrives through 0, 1, 2, … blocks after the first five blocks. Now a sixth one is added. Each path either goes around it or through it. What does that mean for the paths with exactly 2 blocks?

</details>

<details>
<summary>Hint 2: all lengths at once</summary>

Keep a table with one row for each length. A new block adds to each row the row above it, multiplied by the matrix.

</details>

## Theory

### Multiplying out

After all blocks, the result is

$$(I + A_L) \cdots (I + A_2)(I + A_1)\, x$$

Multiply this out as you would $(1 + a)(1 + b) = 1 + a + b + ab$. From each bracket one takes either $I$, the way around, or $A_l$, the way through. Each of the $2^L$ choices is one path. $\binom{L}{k}$ of them go through exactly $k$ blocks.

Let $P_k$ be the sum over all paths of length $k$ so far. A new block $A$ gives

$$P_k \leftarrow P_k + A\, P_{k-1}$$

So $L$ blocks take about $L^2 / 2$ such steps, instead of $2^L$.

### Why the long ones do not count

Suppose that each block changes the length of a vector by a factor $a$, and that the directions are random. Then the $\binom{L}{k}$ contributions of length $k$ add up like steps of a random walk, to about $\sqrt{\binom{L}{k}}\, a^k$. For $L = 50$ and $a = 0.1$, that is 1, 0.71, 0.35, 0.14, 0.05: there are more and more paths, but each one is ten times weaker.

## Explanation

The same holds for the gradient on its way back. It is multiplied by $I + J_l^\top$ for each block, where $J_l$ is the Jacobian of $f_l$. One of the terms is $I \cdot I \cdots I$: a direct path on which nothing gets lost. Without the additions there is only one path, through all 50 blocks, and [it shrinks with each of them](dl-training-vanishing-exploding-gradients).

One can see the paths in a trained network. If one takes out a single block, a network with such additions gives nearly the same answers: half of the paths are still there. A network without them is ruined, since its only path is cut.

It also explains how one starts. If the last matrix of every block begins with zeros, the whole network does nothing at first, however deep it is. Then the blocks become useful one after the other.

Every block needs the same shape at both ends, or one cannot add. Where the shape has to change, the way around gets a small matrix of its own.

Transformers work like this throughout: attention and the layers after it only ever add to a vector that runs through the whole model.

## Afterwards

<details>
<summary>What does a residual block compute?</summary>

Its input plus a function of it, $h + f(h)$.

</details>

<details>
<summary>How many paths lead through $L$ residual blocks, and which of them dominate?</summary>

$2^L$. If each block changes little, the short ones that go through only a few blocks.

</details>

<details>
<summary>Why does the gradient not vanish in a residual network?</summary>

There is a path around all blocks, on which it is not multiplied by anything.

</details>
