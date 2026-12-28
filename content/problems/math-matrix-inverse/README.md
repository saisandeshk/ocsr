---
name: math-matrix-inverse
title: Does this map lose area?
tags: [math, linear-algebra, determinant]
difficulty: Beginner
---

## Statement

A $2 \times 2$ matrix moves every point of the plane. A picture gets turned, stretched, slanted or turned over, and every shape in it grows or shrinks by the same factor. This factor is the *determinant*. If it is 0, the whole plane is pressed onto a line, and nobody can say where a point came from. Otherwise there is a way back, the inverse matrix.

Write two functions.

`area_factor(A)` finds the factor by its meaning: send the four corners of the square from $(0, 0)$ to $(1, 1)$ through $A$, and measure the area of what comes out. `area` is in the starter. It takes corners $(K, 2)$ in their order, and is negative if they run clockwise. So the factor is negative for a map that turns the picture over, as a mirror does. Return a `float`.

`undo(A)` returns the inverse of

$$A = \begin{bmatrix} a & b \\ c & d \end{bmatrix}, \qquad A^{-1} = \frac{1}{ad - bc} \begin{bmatrix} d & -b \\ -c & a \end{bmatrix}$$

### Example

A slanted stretch makes everything six times as large. A mirror keeps the size and turns the picture over. The last map puts all points on a line.

```python
for A in ([[3, 1], [0, 2]], [[0, 1], [1, 0]], [[1, 2], [2, 4]]):
    print(area_factor(np.array(A)))
print(undo(np.array([[3, 1], [0, 2]])).round(3))
```

```text output
6.0
-1.0
0.0
[[ 0.333 -0.167]
 [ 0.     0.5  ]]
```

### Rules

- The corners of the square are $(0,0), (1,0), (1,1), (0,1)$, in this order.
- `undo` raises a `ValueError` if the factor is 0. The tests for this use whole numbers, so it is exactly 0.
- Use nothing from `np.linalg`. `A` is not changed.

### Hints

<details>
<summary>Hint 1: many points at once</summary>

The corners stand in the rows of an array $(4, 2)$. One point goes through the matrix as $A x$. Which product does it for all rows, and gives $(4, 2)$ again?

</details>

<details>
<summary>Hint 2: the way back</summary>

You have the number below the line already: compare $ad - bc$ with what `area_factor` gives.

</details>

## Theory

### Why the area is $ad - bc$

The square becomes a parallelogram with the sides $(a, c)$ and $(b, d)$, the columns of $A$. Taking a multiple of one side away from the other slants it and keeps its area, since base and height stay the same. Take $\frac{b}{a}$ times the first side away from the second, and it becomes $(0,\ d - \frac{b}{a} c)$. A parallelogram with an upright side of length $h$ and a horizontal width $a$ has the area $a \cdot h$, here

$$a \left(d - \frac{bc}{a}\right) = ad - bc$$

### Why one factor holds for every shape

Cover a shape with tiny squares. A linear map does the same to each of them, wherever it lies. All grow by the same factor, and so does their sum.

From this follows without any calculation that $\det(AB) = \det A \cdot \det B$. First everything grows by one factor, then by the other. And the inverse has the factor $\frac{1}{\det A}$.

## Explanation

The corners go through the map as `corners @ A.T`. A point in a row is a transposed column, and $(A x)^\top = x^\top A^\top$. With `corners @ A`, the area comes out right as well, since $A$ and $A^\top$ have the same determinant, but the shape is another one.

For larger matrices, the determinant is the factor for volumes. It is computed from the pivots of the [elimination](math-gaussian-elimination), not by a formula.

A factor of exactly 0 is a clear answer. A small one is not a warning by itself: a map that shrinks everything to a tenth has the factor 0.01 and is undone without any trouble. What a bad matrix looks like is [the next problem](numpy-inverse-and-determinant).

## Afterwards

<details>
<summary>What does the determinant of a $2 \times 2$ matrix say about a picture that goes through it?</summary>

By which factor all areas change. A minus says that the picture is turned over.

</details>

<details>
<summary>Why does a matrix with determinant 0 have no inverse?</summary>

It presses the plane onto a line or a point. Many points land in the same place, and nothing can tell them apart again.

</details>

<details>
<summary>What is $\det(AB)$, and why?</summary>

$\det A \cdot \det B$. The areas grow by one factor and then by the other.

</details>
