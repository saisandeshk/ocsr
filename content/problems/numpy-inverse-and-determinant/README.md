---
name: numpy-inverse-and-determinant
title: How many digits of the answer are left?
tags: [math, linear-algebra, numerics]
difficulty: Intermediate
---

## Statement

`np.linalg.solve` always answers with 16 digits. How many of them mean something? If two equations say nearly the same, a tiny change in the measurements moves the solution a long way. Many programs look at the determinant and warn if it is small. That is the wrong number. What counts is the *condition number*:

$$\kappa(A) = \lVert A \rVert \cdot \lVert A^{-1} \rVert, \qquad \lVert A \rVert = \max_i \sum_j |a_{ij}|$$

The size $\lVert A \rVert$ is the largest sum of absolute values in a row. If the numbers in $b$ are off by one part in a million, the solution of $Ax = b$ can be off by $\kappa$ parts in a million, but not by more.

Write two functions.

`condition_number(A)` returns $\kappa$ for an $(N, N)$ matrix, as a `float`. If $A$ has no inverse, it is `math.inf`.

`digits_left(A, digits)` says how many digits of the solution can be trusted if $b$ is right to `digits` digits. A condition number of $10^k$ costs $k$ of them:

$$\text{digits} - \log_{10} \kappa(A)$$

### Example

Two equations that nearly agree. The last digit of $b$ changes by one, and $(1, 1)$ becomes $(0, 2)$. Of six digits, 1.4 are left. The other matrix has a determinant of $10^{-20}$ and is as good as a matrix can be.

```python
A = np.array([[1.0, 1.0], [1.0, 1.0001]])
for b in ([2.0, 2.0001], [2.0, 2.0002]):
    print(np.linalg.solve(A, b).round(6))
print(round(condition_number(A)), round(digits_left(A, 6), 2))
B = 0.1 * np.eye(20)
print(f"{np.linalg.det(B):.0e}", condition_number(B))
```

```text output
[1. 1.]
[0. 2.]
40004 1.4
1e-20 1.0
```

### Rules

- `np.linalg.inv` is allowed. It raises `np.linalg.LinAlgError` for a matrix without an inverse.
- `digits_left` is never negative: where nothing can be trusted, it is 0.
- `A` is not changed.

### Hints

<details>
<summary>Hint 1: the size of a matrix</summary>

Take absolute values first and then add up along each row. Along which axis does the sum run?

</details>

<details>
<summary>Hint 2: no inverse</summary>

What does Python offer for a call that may raise an error, if you want to answer in place of it?

</details>

## Theory

### Where the bound comes from

For every vector, $\lVert A x \rVert \le \lVert A \rVert \lVert x \rVert$, if the size of a vector is its largest absolute value. Let $b$ be off by $\Delta b$. The solution is then off by $\Delta x = A^{-1} \Delta b$. So

$$\lVert \Delta x \rVert \le \lVert A^{-1} \rVert \lVert \Delta b \rVert \quad\text{and}\quad \lVert b \rVert \le \lVert A \rVert \lVert x \rVert$$

Multiplying the two and sorting gives

$$\frac{\lVert \Delta x \rVert}{\lVert x \rVert} \le \lVert A \rVert \lVert A^{-1} \rVert\, \frac{\lVert \Delta b \rVert}{\lVert b \rVert}$$

This holds for the worst $b$ and the worst error. Usually one is luckier.

### Why the determinant says nothing

Multiply the matrix by 0.1, as if one measured in other units. With 20 rows, the determinant shrinks by $10^{20}$, and the problem is as hard as before. In $\kappa$, one size shrinks by 10 and the other grows by 10, and nothing changes.

## Explanation

The best value is 1, for matrices that stretch everything alike. Beyond $10^{16}$, not one digit of a 64-bit float can be trusted, even if $b$ is exact, since $A$ itself is rounded when it is stored. In this region, `np.linalg.inv` may raise no error although the exact matrix has no inverse. A matrix such as `[[1, 2, 3], [4, 5, 6], [7, 8, 9]]` gets an inverse with numbers around $10^{15}$, or an error, depending on the last digit. The condition number tells the truth in both cases.

`np.linalg.cond` measures the size in another way by default, as the largest stretch of a vector. The two differ by a factor of at most $N$, so the number of digits is nearly the same. `np.linalg.cond(A, np.inf)` is the one of this page.

In data, a large condition number comes from columns that nearly say the same, such as a length in meters and in feet. [Ridge regression](regularized-linear-models-ridge-regression) adds something to the diagonal, and that is a cure for it.

## Afterwards

<details>
<summary>What does a condition number of $10^8$ mean for the solution of $Ax = b$?</summary>

Eight digits can get lost. If $b$ is right to ten digits, two of them are left.

</details>

<details>
<summary>Does a determinant of $10^{-20}$ show that a matrix is nearly without an inverse?</summary>

No. It depends on the units and on the size of the matrix. A tenth of the identity with 20 rows has it, and is as good as can be.

</details>

<details>
<summary>What do matrices with a large condition number look like?</summary>

Some of their rows, or columns, are nearly mixtures of the others.

</details>
