---
name: math-matrix-multiplication
title: Several steps, one matrix
tags: [math, linear-algebra, matrices]
difficulty: Beginner
---

## Statement

Turn a picture, then stretch it, then turn it back: every point goes through three matrices. A graphics card does it for millions of points, so it first makes a single matrix that does all three steps at once. That is what the matrix product is for. $AB$ is the matrix that does the same as $B$ first and $A$ afterwards:

$$(AB)\,x = A\,(B x), \qquad (AB)_{ij} = \sum_{p} a_{ip}\, b_{pj}$$

Write two functions.

`matmul_from_scratch(a, b)` returns the product of `a`, $(M, K)$, and `b`, $(K, N)$, as an array $(M, N)$, with loops of your own.

`one_map(maps)` gets a list of matrices in the order in which they are applied, the first one first. It returns the single matrix that does the same as all of them in a row.

### Example

A quarter turn to the left, and a stretch by 3 along the first axis. Turning first and then stretching is not the same as the other way around: look at where the point $(1, 0)$ goes.

```python
turn = np.array([[0, -1], [1, 0]])
stretch = np.array([[3, 0], [0, 1]])
point = np.array([1, 0])
print(one_map([turn, stretch]) @ point)
print(one_map([stretch, turn]) @ point)
```

```text output
[0 1]
[0 3]
```

### Rules

- Do not use `@`, `np.matmul`, `np.dot` or `np.einsum`. Adding up the products of a row and a column with `np.sum` is fine.
- If the inner lengths differ, `matmul_from_scratch` raises a `ValueError`.
- Whole numbers give an array of whole numbers.
- `maps` holds at least one matrix. They need not be square, but each one fits the one before.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: one entry</summary>

The entry in row $i$ and column $j$ needs one row of `a` and one column of `b`. Which ones? How long are both?

</details>

<details>
<summary>Hint 2: the order of a chain</summary>

Write down what happens to a point $x$: first $M_1 x$, then $M_2 (M_1 x)$. On which side does each new matrix come?

</details>

## Theory

### Why it is computed in this strange way

Column $j$ of a matrix is what becomes of the vector $e_j$, which has a 1 at place $j$ and zeros elsewhere. So what is column $j$ of the matrix that does $B$ and then $A$? First $B$ takes $e_j$ to its column $b_j$. Then $A$ takes this to $A\, b_j$. Column $j$ of $AB$ is $A$ times column $j$ of $B$. Written out for each entry, this is the formula with the sum. It was not chosen, it follows from "one after the other".

### What may be changed, and what not

The order matters, as the example shows. Where the brackets stand does not: $(CB)A$ and $C(BA)$ both say "first $A$, then $B$, then $C$".

## Explanation

A chain is read from right to left, because the vector stands on the right: $M_3 M_2 M_1 x$. In the code, each new matrix therefore goes to the left of what is there. Writing `matmul(result, m)` multiplies in the wrong order, and with square matrices nobody complains.

Without the check of the lengths, NumPy often complains by itself, but not always. If one of the inner lengths is 1, `row * column` spreads the single number over the other, and a wrong result comes out without a word.

`np.result_type(a, b)` asks NumPy which type holds both. `np.zeros((M, N))` alone would turn whole numbers into floats.

Real libraries compute the same sums and arrange them differently: in blocks that fit into the cache, with several numbers per instruction. For matrices of 1,000 rows, that is more than a thousand times faster than loops in Python.

Neural networks need something between two matrices. Two linear layers in a row are one map, and `one_map` would find it. Only a function that is not linear, such as [ReLU](dl-activation-relu), makes the second layer worth its weights.

## Afterwards

<details>
<summary>What does the matrix $AB$ do to a vector?</summary>

What $B$ does, and after that what $A$ does.

</details>

<details>
<summary>What is column $j$ of $AB$?</summary>

$A$ times column $j$ of $B$.

</details>

<details>
<summary>Why is a network of linear layers without anything between them no better than one layer?</summary>

The product of their matrices does the same in a single step.

</details>
