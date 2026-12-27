---
name: seq-attention-softmax-last-axis
title: Softmax over the last axis
tags: [transformers, attention]
difficulty: Beginner
---

## Statement

Attention turns a row of scores into weights that add up to 1. The scores come in every shape: one sequence is `(query, key)`, a batch is `(batch, query, key)`, and with several heads it is `(batch, heads, query, key)`. The weights always run along the **last** axis.

Write `softmax_last_axis(Z)`. It returns an array of the same shape as `Z`, in which every row along the last axis is

$$p_i = \frac{e^{z_i}}{\sum_j e^{z_j}}$$

### Example

One query with three keys. The largest score gets most of the weight, and the others keep some.

```python
softmax_last_axis(np.array([[1.0, 2.0, 3.0]]))
```

```text output
[[0.09003057 0.24472847 0.66524096]]
```

### Rules

- `Z` has one axis or more, of any length from 1. The result has its shape.
- Every row of the result adds up to 1.
- Scores may be large. A row of `[1000.0, 1000.0]` gives `[0.5, 0.5]`, and no `inf` or `nan` appears on the way.
- `Z` itself stays as it was.

### Hints

<details>
<summary>Hint 1: one row first</summary>

Write it for a single row of three numbers. Which two steps are there, and which of them has to know about the other numbers of the row?

</details>

<details>
<summary>Hint 2: every row at once</summary>

A sum along the last axis takes that axis away, so its shape no longer fits under `Z`. There is an argument of `np.sum` that keeps the axis with length 1.

</details>

<details>
<summary>Hint 3: when the scores are large</summary>

`np.exp(1000.0)` is `inf`. Add the same number to every score of a row, and the weights stay as they are. Which number would make the largest exponent 0?

</details>

## Theory

### Why the exponential

The weights have to be positive and add up to 1. Dividing the scores by their sum would do neither, as soon as one of them is negative. $e^{z}$ is positive for every $z$, and it grows with $z$, so the order of the scores survives. After that, dividing by the sum gives a row that adds up to 1.

### Only the differences count

Take a constant $c$ away from every score of a row:

$$\frac{e^{z_i - c}}{\sum_j e^{z_j - c}} = \frac{e^{-c}\, e^{z_i}}{e^{-c} \sum_j e^{z_j}} = \frac{e^{z_i}}{\sum_j e^{z_j}}$$

The factor $e^{-c}$ stands above and below, and cancels. With $c = \max_j z_j$, every exponent is at most 0, so every $e^{z_i - c}$ lies between 0 and 1.

## Explanation

The largest score of each row is subtracted before `exp`. `keepdims=True` leaves the last axis in place with length 1, so the maximum and the sum have the shape `(..., 1)` and broadcast along the row they belong to. Nothing in the code depends on how many axes stand before the last one, so the same three lines serve one row, a batch and a batch with heads.

A score of `-inf` works as well, as long as one score of the row is finite: $e^{-\infty}$ is 0. That is how attention hides positions behind a mask.

### Complexity

- Time: one pass over the $n$ numbers of `Z`, $O(n)$.
- Space: $O(n)$ for the result.

## Afterwards

<details>
<summary>Why may you subtract the largest score of a row before `exp`?</summary>

Subtracting the same number from every score multiplies every $e^{z_i}$ and their sum by the same factor, and the factor cancels. It keeps the largest exponent at 0, so nothing overflows.

</details>

<details>
<summary>What does `keepdims=True` do in `Z.max(axis=-1, keepdims=True)`?</summary>

It keeps the last axis with length 1. For `Z` of shape `(8, 12, 5, 5)` the result is `(8, 12, 5, 1)`, which broadcasts against `Z` row by row. Without it the shape would be `(8, 12, 5)`, which broadcasts along the wrong axes or not at all.

</details>
