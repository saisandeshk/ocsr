---
name: math-qr-decomposition
title: What Gram-Schmidt did, written down
tags: [math, linear-algebra, orthogonality]
difficulty: Intermediate
---

## Statement

[Gram-Schmidt](math-gram-schmidt) turns the columns of a matrix into axes at right angles. If one keeps the numbers that come up on the way, the matrix can be put together again, $A = QR$. The columns of $Q$ are the axes. $R$ tells how each column of $A$ is made of them:

$$a_j = r_{1j}\, q_1 + r_{2j}\, q_2 + \dots + r_{jj}\, q_j$$

Column $j$ needs only the first $j$ axes, so $R$ has zeros below its diagonal.

This makes systems simple to solve. For $QRx = b$, multiply with $Q^\top$. Since $Q^\top Q = I$, what is left is a triangle, $R x = Q^\top b$. And if $A$ has more rows than columns, so that there is no exact solution, the same line gives the $x$ for which $Ax$ comes closest to $b$.

Write two functions.

`qr_decompose(A)` returns the pair `(Q, R)`. `A` and `Q` are $(M, N)$ with $M \ge N$, and `R` is $(N, N)$.

`solve_with_qr(A, b)` returns that $x$, $(N,)$, for a `b` of shape $(M,)$.

### Example

The first column has length 5, and that is the first number in $R$. Below, a line through three points: height at 0 and slope.

```python
Q, R = qr_decompose(np.array([[3.0, 1.0], [4.0, 2.0]]))
print(Q.round(3))
print(R.round(3))
A = np.array([[1.0, 0.0], [1.0, 1.0], [1.0, 2.0]])
print(solve_with_qr(A, np.array([1.0, 3.0, 4.0])).round(3))
```

```text output
[[ 0.6 -0.8]
 [ 0.8  0.6]]
[[5.  2.2]
 [0.  0.4]]
[1.167 1.5  ]
```

### Rules

- The diagonal of $R$ is positive. With this rule, there is only one right answer.
- No column of $A$ is a mixture of the others.
- Use nothing from `np.linalg` but `norm`.
- Nothing that is passed in gets changed, and `A` may hold whole numbers.

### Hints

<details>
<summary>Hint 1: which number goes where</summary>

Column $j$ loses its shadow on axis $i$. The length of this shadow is a dot product. In which row and which column of $R$ does it stand? And what stands on the diagonal?

</details>

<details>
<summary>Hint 2: the triangle</summary>

The last equation of $Rx = Q^\top b$ has a single unknown. From there, go up.

</details>

## Theory

### Where the closest solution comes from

The columns of $A$ span a plane, or something of a higher dimension, and $b$ usually lies outside. The closest point in it is the shadow of $b$, which is $Q Q^\top b$: the sum of the shadows on all axes. So one looks for the $x$ with $Q R x = Q Q^\top b$, and that is the one with $R x = Q^\top b$.

### Why not with $A^\top A$

The usual formula for the closest solution is $A^\top A x = A^\top b$. It is right, and it squares the [condition number](numpy-inverse-and-determinant). If $A$ loses 7 digits, $A^\top A$ loses 14, and of 16 digits 2 are left. With $Q$ and $R$, only the 7 are gone. This is why `np.linalg.lstsq` works with orthogonal matrices too.

## Explanation

The entries above the diagonal are the dot products, and those on it the lengths that were divided away. The loop is that of Gram-Schmidt. It computes each shadow from what is left of the column, which keeps the axes at right angles.

`np.linalg.qr` often returns negative numbers on the diagonal of $R$, and an axis with the opposite sign to go with it. Both are right: a minus in $q_j$ and one in row $j$ of $R$ cancel. If one compares results, one has to agree on a sign first.

For a square matrix, the product of the diagonal of $R$ is the size of the determinant. Axes at right angles change no volume, so all the stretching is in $R$.

## Afterwards

<details>
<summary>What do $Q$ and $R$ hold?</summary>

The columns of $Q$ are axes of length 1 at right angles. $R$ is a triangle with the coordinates of the columns of $A$ on these axes.

</details>

<details>
<summary>How do you solve $Ax = b$ with $A = QR$?</summary>

Compute $Q^\top b$, and solve the triangle $Rx = Q^\top b$ from the bottom up.

</details>

<details>
<summary>Why is QR better for fitting than the equation $A^\top A x = A^\top b$?</summary>

$A^\top A$ has the squared condition number, so twice as many digits get lost.

</details>
