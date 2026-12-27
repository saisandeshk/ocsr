---
name: math-householder-reflections
title: A mirror that clears a column
tags: [math, linear-algebra, orthogonality]
difficulty: Advanced
---

## Statement

A mirror changes no length and no angle. Place it well, and it throws a vector $x$ exactly onto the first axis: one number is left, and zeros below it. That is what an elimination step does to a column, but a mirror never makes a rounding error larger. The QR decomposition in nearly every library is a row of such mirrors.

A mirror is given by a vector $v$ that stands at a right angle to its surface. It sends $a$ to

$$a - 2\, \frac{v \cdot a}{v \cdot v}\, v \qquad\text{or, as a matrix,}\qquad H = I - 2\, \frac{v v^\top}{v^\top v}$$

Write three functions. All vectors are $(N,)$.

- `householder_vector(x)` returns a $v$ whose mirror sends $x$ to $(-s\, \lVert x \rVert, 0, \dots, 0)$, where $s$ is the sign of $x_1$. It is $v = x + s\, \lVert x \rVert\, e_1$, with $e_1 = (1, 0, \dots, 0)$.
- `householder_matrix(v)` returns $H$, $(N, N)$.
- `apply_householder(v, a)` sends `a` through the mirror without building $H$. `a` is a vector $(N,)$ or a matrix $(N, K)$, whose columns are each mirrored. The result has the shape of `a`.

### Example

$(3, 4)$ has length 5 and is thrown to $(-5, 0)$. The second column of the matrix goes through the same mirror and keeps its length.

```python
v = householder_vector(np.array([3.0, 4.0]))
print(v)
print(householder_matrix(v).round(3))
print(apply_householder(v, np.array([[3.0, 1.0], [4.0, 0.0]])).round(3))
```

```text output
[8. 4.]
[[-0.6 -0.8]
 [-0.8  0.6]]
[[-5.  -0.6]
 [ 0.  -0.8]]
```

### Rules

- The sign of 0 counts as $+1$.
- For $x = 0$, $v$ is the zero vector. The mirror of the zero vector changes nothing: `householder_matrix` gives the identity, and `apply_householder` a copy of `a`.
- `apply_householder` never builds an $(N, N)$ matrix.
- Return arrays of floats, and change nothing that is passed in.

### Hints

<details>
<summary>Hint 1: where does the mirror stand?</summary>

Draw $x$ and the place where it should land, at the same distance from 0. The mirror runs through the middle between them. Which direction is at a right angle to it?

</details>

<details>
<summary>Hint 2: without the matrix</summary>

In $a - 2 \frac{v \cdot a}{v \cdot v} v$, the bracket is one number for each column of `a`. How do you get all of these numbers with one product? And how do you make a matrix from a column $v$ and a row of numbers?

</details>

## Theory

### Why this vector is the right one

A mirror sends $x$ to $y$ if both have the same length and $v$ is their difference, since the surface then lies in the middle. The target is $y = -s \lVert x \rVert e_1$, so

$$v = x - y = x + s\, \lVert x \rVert\, e_1$$

### Why the sign is chosen this way

The target could also be $+s \lVert x \rVert e_1$. Then the first entry of $v$ would be $x_1 - s \lVert x \rVert$. If $x$ already lies nearly on the first axis, these are two nearly equal numbers, and the difference keeps only a few digits, or none. With the other sign, two numbers of the same sign are added, and nothing gets lost.

## Explanation

`np.sign(0.0)` is 0. With it, a vector that starts with 0 gets $v = x$, and that mirror sends $x$ to $-x$. So the sign is written out.

To apply the mirror takes about $4 N K$ operations. With the matrix $H$ it would be $2 N^2 K$, and building it needs memory for $N^2$ numbers. For the mirror, $v$ says everything.

A mirror is its own inverse, $H H = I$, and it is symmetric. Its determinant is $-1$, because it turns one direction over and leaves the others.

To decompose a matrix, one clears the first column with a mirror, then takes the matrix without its first row and column, and goes on: [QR with mirrors](math-householder-qr). In contrast to [Gram-Schmidt](math-gram-schmidt), $Q$ is here a product of mirrors, so its right angles do not depend on the matrix.

## Afterwards

<details>
<summary>Which vector $v$ describes the mirror that sends $x$ to $y$, if both have the same length?</summary>

Their difference, $v = x - y$.

</details>

<details>
<summary>Why is $x$ sent to $-s \lVert x \rVert e_1$, with the sign opposite to $x_1$?</summary>

Then the first entry of $v$ is a sum of two numbers with the same sign. The other choice subtracts nearly equal numbers and loses digits.

</details>

<details>
<summary>Why does nobody build the matrix of a mirror?</summary>

$v$ says everything. Applying it directly takes a number of steps that grows with $N$ for each column, not with $N^2$.

</details>
