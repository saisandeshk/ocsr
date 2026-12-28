---
name: math-eigenvalues-eigenvectors
title: Where do people live in the long run?
tags: [math, linear-algebra, eigenvalues]
difficulty: Intermediate
---

## Statement

Every year, 10% of the people in the city move to the country, and 20% of those in the country move to the city. One year is a matrix times a vector:

$$x' = A x, \qquad A = \begin{bmatrix} 0.9 & 0.2 \\ 0.1 & 0.8 \end{bmatrix}$$

What does it look like in fifty years? In some directions, $A$ does nothing but stretch: $A v = \lambda v$. Such a $v$ is an *eigenvector* and $\lambda$ its *eigenvalue*. Along these directions, fifty years are the factor $\lambda^{50}$.

Write two functions for $2 \times 2$ matrices.

`eigen_pairs(A)` returns a list of two pairs `(value, vector)`. The eigenvalues are the solutions of

$$\lambda^2 - (a + d)\,\lambda + (ad - bc) = 0, \qquad A = \begin{bmatrix} a & b \\ c & d \end{bmatrix}$$

`after(A, x, steps)` returns $A^{\text{steps}} x$, $(2,)$, with the help of the first one and without multiplying with $A$ again and again.

### Example

300 people, all in the city. The eigenvalue 1 belongs to a mix that no longer changes, two in the city for each one in the country. The other part shrinks by 0.7 each year.

```python
A = np.array([[0.9, 0.2], [0.1, 0.8]])
for value, vector in eigen_pairs(A):
    print(round(value, 3), vector.round(3))
for years in (1, 5, 50):
    print(years, after(A, np.array([300.0, 0.0]), years).round(1))
```

```text output
1.0 [0.894 0.447]
0.7 [ 0.707 -0.707]
1 [270.  30.]
5 [216.8  83.2]
50 [200. 100.]
```

### Rules

- The two eigenvalues are real and different, in all tests.
- The pair with the larger eigenvalue comes first. A value is a `float`.
- Each vector is an array $(2,)$ of length 1 whose entry with the largest absolute value is positive. If both are equally large, the first one is positive.
- Use nothing from `np.linalg` but `norm` and `solve`.
- `steps` is 0 or more. Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: from the value to the vector</summary>

$(A - \lambda I)\, v = 0$ says that $v$ is at a right angle to both rows of $A - \lambda I$. In the plane, $(p, q)$ is at a right angle to $(-q, p)$. What if a row is $(0, 0)$? Then the other one still says something.

</details>

<details>
<summary>Hint 2: split, stretch, add</summary>

Write $x = \alpha v_1 + \beta v_2$. This is a system with two unknowns. What does one step make of each part, and what do `steps` of them?

</details>

## Theory

### Where the equation comes from

$A v = \lambda v$ means $(A - \lambda I)\, v = 0$ for a $v \ne 0$. So $A - \lambda I$ sends a whole line to zero, and its [determinant](math-matrix-inverse) is 0:

$$(a - \lambda)(d - \lambda) - bc = 0$$

Multiplied out, that is the equation above. The two solutions add up to $a + d$, the trace, and their product is the determinant.

### What the largest eigenvalue decides

$$A^n x = \alpha\, \lambda_1^n v_1 + \beta\, \lambda_2^n v_2$$

After many steps, the part with the larger $|\lambda|$ outweighs the other. If it is above 1, everything grows, and below 1 everything dies out. Here it is exactly 1, since nobody gets lost: each column of $A$ adds up to 1. How fast the start is forgotten depends on the second one, here $0.7^n$.

## Explanation

Both rows of $A - \lambda I$ are multiples of each other, so either of them gives the vector. One may be zero, or nearly, so the larger one is the safe choice.

The formula for a power is often written $A^n = V \Lambda^n V^{-1}$, with the eigenvectors as columns of $V$. Read from the right, it is the three steps: split into parts, stretch each one, add up again.

For larger matrices, nobody solves such an equation, since its coefficients are far too sensitive. Libraries turn the matrix step by step into a triangle with [orthogonal matrices](math-qr-decomposition), or find the largest one by [multiplying again and again](problem-9-power-iteration). A matrix that is not symmetric can also have complex eigenvalues. Those belong to maps that turn, such as a rotation, where no direction stays as it is.

A recurrent network multiplies by the same matrix at each step. Eigenvalues below 1 make it forget, and above 1 they make it blow up.

## Afterwards

<details>
<summary>What is an eigenvector of a matrix?</summary>

A vector that the matrix only stretches: $Av = \lambda v$. The factor $\lambda$ is its eigenvalue.

</details>

<details>
<summary>How do you compute $A^{50} x$ from the eigenvectors?</summary>

Split $x$ into parts along them, multiply each part with its $\lambda^{50}$, and add up.

</details>

<details>
<summary>A matrix has the eigenvalues 1 and 0.7. What happens to $A^n x$ for large $n$?</summary>

The part along the second one dies out, and what is left lies along the first one.

</details>
