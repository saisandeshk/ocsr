---
name: problem-10-low-rank-reconstruction
title: How many layers does a picture need?
tags: [math, linear-algebra, compression]
difficulty: Intermediate
---

## Statement

A gray picture is a matrix. The [singular value decomposition](math-svd) writes it as a sum of layers, each made of one column and one row, and sorted by how much they contribute:

$$A = s_1 u_1 v_1^\top + s_2 u_2 v_2^\top + \dots$$

If one stops after $k$ layers, one needs $k\,(M + N + 1)$ numbers in place of $M \cdot N$. No other matrix made of $k$ such layers comes closer to $A$. So the only question is where to stop.

The sum of all squared entries of $A$ is $s_1^2 + s_2^2 + \dots$ Stop as soon as the layers so far hold the share `keep` of it.

Write `compress(A, keep)`. `A` is $(M, N)$. Return the pair `(k, B)`: the smallest number of layers with

$$s_1^2 + \dots + s_k^2 \ \ge\ \text{keep} \cdot (s_1^2 + s_2^2 + \dots)$$

as an `int`, and the matrix $B$, $(M, N)$, made of these layers.

### Example

A pattern of stripes and a bright spot, with a little noise. Two layers hold 98% of it. Noise has no pattern, so what is left needs nearly all of the others, and in the end more numbers than the picture itself.

```python
rng = np.random.default_rng(0)
A = np.outer(np.ones(40), np.sin(np.arange(60) / 3))
A[10:20, 10:20] += 2
A += 0.1 * rng.normal(size=(40, 60))
for keep in (0.6, 0.9, 0.99, 0.9999):
    k, B = compress(A, keep)
    print(keep, k, k * (40 + 60 + 1), "of", A.size)
```

```text output
0.6 1 101 of 2400
0.9 2 202 of 2400
0.99 8 808 of 2400
0.9999 37 3737 of 2400
```

### Rules

- `np.linalg.svd` is allowed.
- `keep` is above 0 and at most 1. The share counts as reached if less than `1e-9` of the whole is missing.
- `A` is not all zeros, and is not changed.

### Hints

<details>
<summary>Hint 1: how much is held after each layer</summary>

Square the singular values and look at their running sums. Which of them is the first one that is large enough?

</details>

<details>
<summary>Hint 2: only the first layers</summary>

You have `U`, `s` and `Vt`. Which columns, which values and which rows belong to the first $k$ layers?

</details>

## Theory

### Why the squares add up

The sum of the squared entries of a matrix does not change when it is turned, since a turn keeps the length of every column. Turned by $U^\top$ and $V$, $A$ becomes $S$, with the singular values on its diagonal. So the sum is $s_1^2 + s_2^2 + \dots$ What is missing after $k$ layers is $s_{k+1}^2 + s_{k+2}^2 + \dots$, for the same reason. That is the squared error of $B$.

### Why nothing better exists

A matrix of $k$ layers sends all but $k$ directions to zero. Among the first $k + 1$ directions $v_i$, there is thus always a mix that it loses, and $A$ stretches this mix at least by $s_{k+1}$. So every such matrix makes an error of at least $s_{k+1}$ somewhere, and $B$ makes no larger one. For the sum of squares the same is true, and the proof is longer.

## Explanation

The number of layers is the number of running sums that are still too small, plus one. `np.searchsorted` finds it, since the sums only grow. The tolerance is needed for `keep = 1`: the last running sum can miss the whole by a hair.

`(U[:, :k] * s[:k]) @ Vt[:k]` multiplies thin matrices. Setting the other singular values to 0 and multiplying everything gives the same matrix with more work.

For photographs, JPEG is much better, since it cuts the picture into small blocks and knows what eyes do not see. The method is at its best where rows are alike: ratings of films by people, words in documents, the weights of a layer. [LoRA](numpy-matrix-multiplication) turns it around and trains only a change with few layers.

## Afterwards

<details>
<summary>What do the squared singular values of a matrix add up to?</summary>

To the sum of its squared entries.

</details>

<details>
<summary>You keep the first $k$ layers of the decomposition. How large is the error?</summary>

The sum of the squared errors is the sum of the squares of the singular values that were left out. No other matrix with $k$ layers has a smaller one.

</details>

<details>
<summary>How many numbers does an $M \times N$ matrix with $k$ layers need?</summary>

$k\,(M + N + 1)$: a column, a row and a value for each layer.

</details>
