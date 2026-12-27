---
name: problem-12-gradient-of-a-quadratic
title: The best prices, from a slope that is zero
tags: [math, calculus, optimization]
difficulty: Intermediate
---

## Statement

Near its lowest point, nearly every smooth function looks like a bowl:

$$f(x) = \tfrac{1}{2}\, x^\top A\, x + b^\top x$$

For a bowl, no search is needed. At the bottom all slopes are zero, and that is a system of linear equations. So one needs the gradient, written with matrices. It contains a trap: $A$ is often not symmetric.

Write two functions. `A` is $(N, N)$, `b` and `x` are $(N,)$.

`slope(A, b, x)` returns the gradient of $f$ at `x`, $(N,)$.

`lowest(A, b)` returns the point with the smallest $f$, $(N,)$.

### Example

A café sells $80 - 20p_1 + 8p_2$ cups of coffee and $50 + 2p_1 - 10p_2$ cups of tea at the prices $p_1$ and $p_2$. Who finds one too dear takes the other, but not to the same degree. The money taken in is price times cups. Its negative is a bowl with the `A` and `b` below, and the best prices are 3 and 4.

```python
A = np.array([[40.0, -16.0], [-4.0, 20.0]])
b = np.array([-80.0, -50.0])
p = lowest(A, b)
print(p, slope(A, b, p))
print(slope(A, b, np.array([3.0, 3.0])))
cups = np.array([80 - 20 * p[0] + 8 * p[1], 50 + 2 * p[0] - 10 * p[1]])
print(cups, p @ cups)
```

```text output
[3. 4.] [0. 0.]
[ 10. -20.]
[52. 16.] 220.0
```

### Rules

- `A` need not be symmetric. $x^\top A\, x$ is positive for every $x \neq 0$, so there is exactly one lowest point.
- `np.linalg.solve` is allowed. No steps downhill: `lowest` is exact up to rounding.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: two inputs on paper</summary>

Write out $\frac{1}{2}(a_{11} x_1^2 + a_{12} x_1 x_2 + a_{21} x_2 x_1 + a_{22} x_2^2)$ and take the slope along $x_1$. Which entries of $A$ occur in it?

</details>

<details>
<summary>Hint 2: from the slope to the point</summary>

Set the gradient to zero. Which matrix stands in front of $x$, and what stands on the other side?

</details>

## Theory

### The gradient, entry by entry

$x^\top A\, x = \sum_i \sum_j a_{ij}\, x_i x_j$. The input $x_k$ occurs once as the left factor and once as the right one. By the product rule, both give a term:

$$\frac{\partial}{\partial x_k} \tfrac{1}{2} \sum_{i,j} a_{ij} x_i x_j = \tfrac{1}{2} \Big( \sum_j a_{kj} x_j + \sum_i a_{ik} x_i \Big)$$

The first sum is row $k$ of $A$ with $x$, the second one is column $k$. Together with $b$:

$$\nabla f(x) = \tfrac{1}{2}\,(A + A^\top)\, x + b$$

For a symmetric $A$ this is $Ax + b$, the formula from the books. It looks like the derivative of $\frac{1}{2}ax^2 + bx$, and it is wrong if $A$ is not symmetric.

### Only half of a matrix counts

$x^\top A\, x$ is a number, so it equals its transpose $x^\top A^\top x$. Hence $A$ and $\frac{1}{2}(A + A^\top)$ describe the same bowl. How $-16$ and $-4$ share the $-20$ between them does not matter.

## Explanation

With the formula for symmetric matrices, the café would charge 3.26 and 3.15, and take in 11 less. A solution with the wrong slope looks sound, so test a gradient against [differences](math-partial-derivatives) with a matrix that is not symmetric.

Least squares is such a bowl, with $A = X^\top X$ and $b = -X^\top y$. Its slope set to zero is the [normal equation](problem-46-linear-regression-normal-equation). There $A$ is symmetric from the start.

If $x^\top A x$ can be negative, a point with slope zero still exists, but it is [a saddle or a peak](math-definiteness-classification). The equations do not tell.

For a function that is no bowl, one puts a bowl on it at the current point, jumps to its bottom, and begins again. This is Newton's method.

## Afterwards

<details>
<summary>What is the gradient of $\frac{1}{2} x^\top A x + b^\top x$?</summary>

$\frac{1}{2}(A + A^\top)x + b$. For a symmetric $A$, this is $Ax + b$.

</details>

<details>
<summary>Why may one replace $A$ by $\frac{1}{2}(A + A^\top)$ in $x^\top A x$?</summary>

The number equals its own transpose $x^\top A^\top x$, so the mean of both has the same value for each $x$.

</details>

<details>
<summary>How does one find the lowest point of a bowl without a search?</summary>

Set the gradient to zero and solve the linear equations.

</details>
