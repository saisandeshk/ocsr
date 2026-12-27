---
name: math-svd
title: Turn, stretch, turn (the SVD)
tags: [math, linear-algebra, svd]
difficulty: Advanced
---

## Statement

Whatever a matrix does, it does in three steps: it turns the space, stretches it along the axes, and turns it again. This is the *singular value decomposition*,

$$A = U S V^\top$$

The columns of $V$ are the directions that get stretched, the $s_i$ say by how much, and the columns of $U$ say where they end up. Every matrix has one. That is why it is used for nearly everything: to compress, to find the main directions in data, to see how many columns say something new.

You can build it from something that you know, the eigenvectors of a symmetric matrix. $A^\top A$ is symmetric, and

$$A^\top A = V S^2 V^\top$$

Write `svd_by_hand(A)`. `A` is $(M, N)$ with $M \ge N$. Return `(U, s, Vt)` with the shapes $(M, N)$, $(N,)$ and $(N, N)$, so that `U * s @ Vt` is `A` again.

### Example

This matrix sends the circle to an ellipse. Its long half axis has the length 6.708 and its short one 2.236.

```python
A = np.array([[3.0, 0.0], [4.0, 5.0]])
U, s, Vt = svd_by_hand(A)
print(s.round(3))
print((U * s @ Vt).round(3))
```

```text output
[6.708 2.236]
[[3. 0.]
 [4. 5.]]
```

### Rules

- `np.linalg.eigh` is allowed, and `np.linalg.svd` is not. `eigh` returns the eigenvalues in increasing order, and the vectors in the columns.
- The singular values are positive and in decreasing order.
- The columns of `U` have length 1 and stand at right angles, and so do the rows of `Vt`.
- No column of `A` is a mixture of the others, so no singular value is 0.
- A direction in `V` and its opposite are both right, if `U` fits. The tests accept either.
- `A` is not changed.

### Hints

<details>
<summary>Hint 1: two of the three</summary>

What do the eigenvalues and the eigenvectors of $A^\top A$ give you? Mind the order.

</details>

<details>
<summary>Hint 2: the third one</summary>

$A = U S V^\top$. Multiply with $V$ from the right. What stands in column $i$ of $A V$, and how do you get column $i$ of $U$ from it?

</details>

## Theory

### Why the columns of U stand at right angles

Let $v_i$ and $v_j$ be two eigenvectors of $A^\top A$ of length 1, at a right angle. Then

$$(A v_i) \cdot (A v_j) = v_i^\top A^\top A\, v_j = \lambda_j\, v_i \cdot v_j = 0$$

So the directions $v_i$ are special: $A$ leaves the right angles between them as they are. With $i = j$, the same line says that $A v_i$ has the length $\sqrt{\lambda_i}$. That is the singular value $s_i$, and $u_i = A v_i / s_i$ has length 1.

### What the values tell

The largest $s_1$ is the most that $A$ can stretch any vector, and the smallest the least. Their quotient is the [condition number](numpy-inverse-and-determinant), measured with the usual length. The number of values that are not 0 is the [rank](math-rank-and-nullity). And for a square matrix, their product is the size of the determinant.

## Explanation

`U * s` multiplies each column of `U` with its value, by broadcasting. It is the same as `U @ np.diag(s)`, without building a matrix of zeros.

This way is good for understanding, and it has a price: $A^\top A$ squares the singular values. A value of $10^{-9}$ beside a value of 1 becomes $10^{-18}$, and drowns in the rounding errors. `np.linalg.svd` never forms this product. It works on $A$ itself with [mirrors](math-householder-reflections).

If a singular value is 0, there is nothing to divide by, and the column of $U$ must be chosen freely at a right angle to the others.

For a matrix with more columns than rows, take the decomposition of $A^\top$ and exchange $U$ and $V$.

## Afterwards

<details>
<summary>What do $V$, $S$ and $U$ do in $A = U S V^\top$?</summary>

$V^\top$ turns the space, $S$ stretches along the axes, and $U$ turns the result to where it belongs.

</details>

<details>
<summary>How are the singular values of $A$ connected with $A^\top A$?</summary>

Their squares are its eigenvalues, and the columns of $V$ its eigenvectors.

</details>

<details>
<summary>What does the largest singular value say?</summary>

How much $A$ stretches at most: $\lVert A x \rVert \le s_1 \lVert x \rVert$.

</details>
