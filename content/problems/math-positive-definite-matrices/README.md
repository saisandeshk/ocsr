---
name: math-positive-definite-matrices
title: The square root of a matrix (Cholesky)
tags: [math, linear-algebra, covariance]
difficulty: Intermediate
---

## Statement

You want random heights and weights that belong together: who is tall should mostly be heavier. A random generator gives independent numbers $z$. If you find a matrix $L$ with

$$L L^\top = C$$

then $L z$ has exactly the covariance $C$ that you asked for. So $L$ is something like the square root of $C$.

A number has a real root only if it is not negative. Here it is similar. There is such an $L$ if $C$ is symmetric and *positive definite*, which means $x^\top C x > 0$ for every $x \ne 0$. Otherwise the calculation comes to a root that does not exist, and this is the fastest test for it.

Write `cholesky(C)`. `C` is $(N, N)$ and symmetric. Return the lower triangle $L$, $(N, N)$, with a positive diagonal and zeros above it. If $C$ is not positive definite, raise a `ValueError`.

### Example

Variances 4 and 9, and a covariance of 3. The random numbers made with $L$ have them too. The second matrix claims a correlation above 1, and is refused.

```python
C = np.array([[4.0, 3.0], [3.0, 9.0]])
L = cholesky(C)
print(L.round(3))
print(np.cov(L @ np.random.default_rng(0).normal(size=(2, 100_000))).round(1))
try:
    cholesky(np.array([[1.0, 2.0], [2.0, 1.0]]))
except ValueError as e:
    print("ValueError")
```

```text output
[[2.    0.   ]
 [1.5   2.598]]
[[4. 3.]
 [3. 9.]]
ValueError
```

### Rules

- What stands under a root has to be larger than `1e-12`. If it is not, raise the `ValueError`.
- Use nothing from `np.linalg`.
- `C` may hold whole numbers, and is not changed.

### Hints

<details>
<summary>Hint 1: two by two on paper</summary>

Multiply out $\begin{bmatrix} p & 0 \\ q & r \end{bmatrix} \begin{bmatrix} p & q \\ 0 & r \end{bmatrix}$ and compare with $\begin{bmatrix} 4 & 3 \\ 3 & 9 \end{bmatrix}$. In which order can you find $p$, $q$ and $r$?

</details>

<details>
<summary>Hint 2: one column after the other</summary>

For $i \ge j$, the entry $c_{ij}$ is the dot product of the rows $i$ and $j$ of $L$. All terms but the last one belong to columns that you already know.

</details>

## Theory

### From the product to the formulas

Row $i$ times row $j$ of $L$ gives $c_{ij} = \sum_{k \le j} \ell_{ik} \ell_{jk}$. Take the last term out:

$$\ell_{jj} = \sqrt{c_{jj} - \sum_{k<j} \ell_{jk}^2}, \qquad \ell_{ij} = \frac{1}{\ell_{jj}} \Big( c_{ij} - \sum_{k<j} \ell_{ik} \ell_{jk} \Big)$$

Going through the columns from the left, everything on the right side is known.

### Why a covariance matrix has a root

For data with the covariance $C$, the variance of the mixture $x_1 a_1 + x_2 a_2 + \dots$ of the features is $x^\top C x$. A variance is never negative, and it is 0 only if a mixture of the features is constant. So a covariance matrix is positive definite, unless one feature can be computed from the others.

And $L z$ has the covariance $L\, I\, L^\top = C$, because the $z$ are independent with variance 1.

## Explanation

What stands under the root is what is left of the variance of feature $j$ when the features before it are known. If nothing is left, or less than nothing, no data can have this matrix.

Many programs test for positive definite with all eigenvalues. That is right and takes several times as long. `np.linalg.cholesky` in a `try` is the usual test. It looks only at the lower triangle and does not notice if the matrix is not symmetric.

With $L$ one also solves $Cx = b$ by two walks through triangles, as with [L and U](math-lu-decomposition), for half the work. Regression with Gaussian processes is little more than that. If rounding makes a matrix fail that should pass, one adds something like `1e-8` to the diagonal.

## Afterwards

<details>
<summary>What does positive definite mean?</summary>

$x^\top C x > 0$ for every $x$ that is not 0. For a covariance matrix: every mixture of the features has a variance above 0.

</details>

<details>
<summary>How do you get random vectors with a given covariance $C$?</summary>

Find $L$ with $L L^\top = C$, and multiply $L$ with a vector of independent random numbers of variance 1.

</details>

<details>
<summary>What is a fast test for a positive definite matrix?</summary>

Try the Cholesky decomposition. If a number under a root is not positive, the matrix is not positive definite.

</details>
