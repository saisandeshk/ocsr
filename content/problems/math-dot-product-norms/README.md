---
name: math-dot-product-norms
title: Every distance from dot products
tags: [math, linear-algebra, dot-product]
difficulty: Intermediate
---

## Statement

Which of 100,000 stored vectors is closest to each of 1,000 questions? Search engines ask this all day long. Subtracting each question from each stored vector would fill an array of $1{,}000 \times 100{,}000 \times D$ numbers. There is a way that needs none of these differences, and it starts from the dot product:

$$u \cdot v = \sum_{d=1}^{D} u_d v_d$$

The dot product of a vector with itself is its squared length, $\lVert u \rVert^2 = u \cdot u$. The distance of two vectors is the length of their difference. Multiply this out, and only dot products are left.

Write `squared_distances(X, Y)`. `X` is $(N, D)$ and `Y` is $(M, D)$, with a vector in each row. Return an array $(N, M)$ with

$$d_{ij} = \lVert x_i - y_j \rVert^2$$

### Example

Two questions and three stored vectors. From $(1, 0)$ to $(4, 4)$ it is $3^2 + 4^2 = 25$.

```python
X = np.array([[1.0, 0.0], [0.0, 2.0]])
Y = np.array([[1.0, 0.0], [4.0, 4.0], [0.0, 1.0]])
print(squared_distances(X, Y))
```

```text output
[[ 0. 25.  2.]
 [ 5. 20.  1.]]
```

### Rules

- Use no loop in Python, and build no array with $N \cdot M \cdot D$ numbers.
- No distance is negative, not even by a hair. Rounding alone can lead there, and a root of it would be `nan`.
- Otherwise the usual rounding errors are fine.
- `X` and `Y` are not changed.

### Hints

<details>
<summary>Hint 1: multiply it out</summary>

Write $\lVert x - y \rVert^2$ as the dot product $(x - y) \cdot (x - y)$. It can be multiplied out like $(a - b)^2$. Which three dot products come up?

</details>

<details>
<summary>Hint 2: all pairs at once</summary>

Which matrix product holds $x_i \cdot y_j$ in row $i$ and column $j$? Its shape has to be $(N, M)$.

</details>

<details>
<summary>Hint 3: the squared lengths</summary>

There are $N$ of them for `X` and $M$ for `Y`. One belongs to the rows of the result, the other to the columns. Which shapes do they need so that broadcasting adds them that way?

</details>

## Theory

### From the length to the distance

The dot product can be multiplied out like ordinary numbers:

$$(x - y) \cdot (x - y) = x \cdot x - 2\, x \cdot y + y \cdot y$$

The first and the last part belong to one vector alone. Only the middle one is about the pair, and for all pairs together it is one matrix product, $X Y^\top$. There is no operation for which computers are better prepared.

### The dot product as a measure of agreement

Read the formula from right to left. If two vectors have fixed lengths, a small distance means a large dot product, and the other way around. For vectors of length 1 it is $\lVert x - y \rVert^2 = 2 - 2\, x \cdot y$. So whoever searches among vectors of length 1 may take the largest dot product in place of the smallest distance. Vector databases do that.

## Explanation

The squared lengths of the rows are sums over the last axis. The ones of `X` get the shape $(N, 1)$, and those of `Y`, with the shape $(M,)$, spread along the rows by themselves. If $N = M$, forgetting this gives wrong numbers without any error, which is why one should test with lengths that differ.

The price of the formula is exactness. Two points far from zero and close to each other have large squared lengths that nearly cancel. At a distance of a million from zero, the squares are about $10^{12}$, and an error of about $10^{-4}$ remains. For the search for neighbors that is mostly fine. Equal vectors may get something like $-10^{-10}$ in place of 0, and `np.maximum` puts that right.

`sklearn.metrics.pairwise.euclidean_distances` computes it this way and warns of the same loss. `scipy.spatial.distance.cdist` takes the differences, which is slower and exact.

## Afterwards

<details>
<summary>How do you get the squared distance of two vectors from dot products?</summary>

$x \cdot x - 2\, x \cdot y + y \cdot y$.

</details>

<details>
<summary>All vectors have length 1. Which dot product belongs to the nearest one?</summary>

The largest: the squared distance is $2 - 2\, x \cdot y$.

</details>

<details>
<summary>Why can a squared distance come out slightly negative, and what do you do?</summary>

Large numbers that nearly cancel leave their rounding errors. Replace what is below 0 by 0 before you take a root.

</details>
