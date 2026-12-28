---
name: support-vector-machines-polynomial-kernel
title: A dot product in a space you never enter (polynomial kernel)
tags: [svm, kernels, linear-algebra]
difficulty: Intermediate
---

## Statement

A straight line cannot separate the inside of a circle from the outside. With the squares and products of the columns as [new columns](problem-66-polynomial-features) it can, since a circle is a straight condition on $x_1^2$ and $x_2^2$. The price is the number of columns. A picture with 784 pixels has 2.5 trillion products of up to five of them.

Many methods never need the columns themselves. They need the *dot products* between rows. And these can be had for nothing:

$$k(x, z) = (x \cdot z + c)^g$$

This number is the dot product of $x$ and $z$ in the space of all products of up to $g$ columns. A function like this is called a *kernel*.

- `polynomial_kernel(X, Z, degree=2, coef0=1.0)` returns $k$ for all pairs of rows, with $g$ = `degree` and $c$ = `coef0`. `X` is $(N, D)$ and `Z` is $(M, D)$, and the result is $(N, M)$.
- `expand(X)` goes the long way for degree 2 and $c = 1$. It returns a table with a column for each product, such that the dot product of two of its rows *is* the kernel. It has $\frac{(D + 1)(D + 2)}{2}$ columns: a constant, the $D$ columns themselves, the $D$ squares, and the $\frac{D(D-1)}{2}$ products of two different columns. Some of them need a factor. Find out which one.
- `how_many(D, degree)` returns the number of columns for any degree, as an `int`: the number of products of up to `degree` factors from $D$ columns, where the order of the factors does not matter and a column can occur several times. The constant 1 counts as the product of no factors.

### Example

The short way and the long way give the same table. In the second line stand the sizes of the space for pictures of 784 pixels.

```python
X = np.array([[1.0, 2.0], [3.0, 0.0], [-1.0, 1.0]])
A = expand(X)
print(polynomial_kernel(X, X))
print(np.allclose(A @ A.T, polynomial_kernel(X, X)), A.shape)
print([how_many(784, degree) for degree in (1, 2, 3, 5)])
```

```text output
[[ 36.  16.   4.]
 [ 16. 100.   4.]
 [  4.   4.   9.]]
True (3, 6)
[785, 308505, 80931145, 2515874132157]
```

### Rules

- `X` and `Z` hold floats, and may have different numbers of rows.
- The columns of `expand` may stand in any order. Only the dot products are tested, and the shape.
- `how_many` is exact, also for large numbers.
- No loop over the rows. A loop over the columns is fine.

### Hints

<details>
<summary>Hint 1: find the factors</summary>

Multiply out $(x_1 z_1 + x_2 z_2 + 1)^2$. Each of the six terms has to be a number made from $x$ times the same number made from $z$. What does $2\, x_1 z_1$ become then?

</details>

<details>
<summary>Hint 2: pairs of columns</summary>

`np.triu_indices(D, k=1)` returns two arrays with the numbers of all pairs of different columns. `X[:, i] * X[:, j]` works with arrays for `i` and `j`.

</details>

<details>
<summary>Hint 3: count with bars</summary>

A product of exactly 5 factors out of $D$ columns, or out of $D$ columns *and* the constant 1? With the second view, products with fewer factors are covered as well. `math.comb` helps.

</details>

## Theory

### Where the products come from

For two columns and degree 2:

$$(x_1 z_1 + x_2 z_2 + 1)^2 = x_1^2 z_1^2 + x_2^2 z_2^2 + 2 x_1 x_2 z_1 z_2 + 2 x_1 z_1 + 2 x_2 z_2 + 1$$

Each term splits into a part of $x$ and the same part of $z$. So the row $x$ becomes

$$\left(x_1^2,\; x_2^2,\; \sqrt2\, x_1 x_2,\; \sqrt2\, x_1,\; \sqrt2\, x_2,\; 1\right)$$

The left side costs $D$ multiplications, an addition and a power. The right side costs as many as there are columns.

### What a method needs to use this

If the weights are a mix of the training rows, $w = \sum_i a_i\, \phi(x_i)$, then the score of a new row is

$$w \cdot \phi(x) = \sum_i a_i\; \phi(x_i) \cdot \phi(x) = \sum_i a_i\, k(x_i, x)$$

Neither $w$ nor $\phi(x)$ is ever written down. Support vector machines, ridge regression, PCA and the perceptron can all be rewritten like this. That is called the *kernel trick*.

## Explanation

The trick has a price of its own. The table of all pairs of $N$ training rows has $N^2$ numbers. With a million rows, that are eight terabytes. So kernels are for few rows with many columns, or for few rows and a complicated border.

With $c = 0$ only the products of *exactly* $g$ factors are left. Then a point and its mirror image $-x$ look the same for an even degree. That is why `coef0=0`, the default in scikit-learn's `SVC`, is often a bad choice for the polynomial kernel. For degree 1 and $c = 0$ the result is the ordinary dot product, the *linear kernel*.

The scale of the columns counts a lot. If the numbers are around 100, the kernel of degree 5 gives $10^{20}$ for one pair and next to nothing for another. Bring the columns to [the same size](math-feature-scaling) first.

There are kernels for spaces with infinitely many columns, such as the [RBF kernel](support-vector-machines-rbf-kernel), where the long way does not exist at all.

## Afterwards

<details>
<summary>What does a kernel compute?</summary>

The dot product of two rows in a larger space, without computing the columns of this space.

</details>

<details>
<summary>What must a method look like so that a kernel can be used in it?</summary>

It may use the rows only in dot products with each other. Its weights are a mix of the training rows.

</details>

<details>
<summary>Why are kernels seldom used with a million rows?</summary>

They need a number for each pair of rows, so a table with $10^{12}$ entries.

</details>
