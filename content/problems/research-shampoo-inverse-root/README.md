---
name: research-shampoo-inverse-root
title: The fourth root of a matrix
tags: [linear-algebra, eigenvalues, optimization]
difficulty: Intermediate
---

## Statement

What is $S^{-1/4}$, if $S$ is a matrix? A matrix that gives $S^{-1}$ when it is multiplied with itself four times. One needs such strange powers to correct a gradient that is large in some directions and small in others, for example in the optimizer [Shampoo](research-shampoo-accumulate).

Taking the root of every single number would be something else entirely. The way leads over the *eigenvalues*. A symmetric matrix does one simple thing: along each of its eigenvectors, it stretches by the eigenvalue. So $S = Q \Lambda Q^\top$, with the eigenvectors as columns of $Q$ and the eigenvalues on the diagonal of $\Lambda$. Then

$$S^{p} = Q\, \Lambda^{p}\, Q^\top$$

where the power is taken of each eigenvalue by itself.

- `matrix_power(S, p, eps=0.0)` returns $(S + \varepsilon 1)^p$ for a symmetric matrix $(n, n)$ whose eigenvalues are at least 0. $p$ can be any number. Eigenvalues below $10^{-14}$ times the largest one, also negative ones, come from rounding and count as 0. If $p$ is negative and an eigenvalue plus $\varepsilon$ is still 0, raise a `ValueError`.
- `whiten(X)` uses it. `X` is $(N, d)$, with $N$ examples of $d$ features. Take the mean off every feature and multiply with $C^{-1/2}$, where $C = \frac1N X^\top X$ (of the centered data) is the covariance. Afterwards, the features have the variance 1 and nothing to do with each other.

### Example

```python
S = np.array([[2.0, 1.0], [1.0, 2.0]])
R = matrix_power(S, -0.25)
print(R.round(4))
print((R @ R @ R @ R @ S).round(10) + 0.0)
rng = np.random.default_rng(0)
X = rng.normal(size=(1000, 2)) @ np.array([[3.0, 2.0], [0.0, 0.5]]) + 7
for data in (X, whiten(X)):
    print(np.cov(data.T, bias=True).round(2).tolist())
```

```text output
[[ 0.8799 -0.1201]
 [-0.1201  0.8799]]
[[1. 0.]
 [0. 1.]]
[[9.35, 6.2], [6.2, 4.36]]
[[1.0, -0.0], [-0.0, 1.0]]
```

### Rules

- The result is symmetric, and exact up to rounding.
- In `whiten`, the covariance has no eigenvalue of 0.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: the right function for symmetric matrices</summary>

`np.linalg.eigh` returns the eigenvalues and the eigenvectors, the latter as columns. `np.linalg.eig` is for matrices that are not symmetric. It is slower and can return complex numbers.

</details>

<details>
<summary>Hint 2: a product with a diagonal matrix</summary>

$Q \Lambda^p$ multiplies every column of $Q$ with one number. In NumPy, that is `Q * powers`, without building the diagonal matrix.

</details>

## Theory

### Why the formula is right

Multiply $S^p$ and $S^q$ in this form. In the middle stands $Q^\top Q = 1$, and what is left is $Q \Lambda^{p + q} Q^\top$. So these powers add up as powers of numbers do. In particular, $S^{-1/4}$ four times is $S^{-1}$, and $S^{0}$ is the unit matrix.

For a matrix that is not symmetric, the eigenvectors need not be perpendicular, and there may not even be enough of them. All matrices of the form $G G^\top$ are symmetric with eigenvalues of at least 0, and these are the ones that matter here.

### What whitening does

$C^{-1/2}$ squeezes the cloud of data along every direction by exactly as much as it is stretched there. The new covariance is $C^{-1/2}\, C\, C^{-1/2} = 1$. Long thin clouds slow [gradient descent](math-gradient-descent) down, and round ones do not.

## Explanation

The $\varepsilon$ is needed as soon as $S$ was built from few examples. With 3 gradients, $GG^\top$ of a large matrix has nearly all of its eigenvalues at 0, and a negative power of 0 is infinite. Adding a small number to all eigenvalues says: directions that were never seen are not infinitely important.

An eigenvalue decomposition costs about ten times as much as a matrix product and does not run well on a graphics card. Optimizers therefore compute such powers only every few hundred steps. Or they use a [polynomial of products](dl-training-muon), which approaches the same in a few rounds.

Rounding can make an eigenvalue of 0 into $-10^{-17}$. The fourth root of a negative number is `nan`, so the negative ones are lifted to 0 first.

## Afterwards

<details>
<summary>How does one take any power of a symmetric matrix?</summary>

Decompose it into eigenvectors and eigenvalues, take the power of each eigenvalue, and put it together again.

</details>

<details>
<summary>What is whitening, and which power of which matrix does it need?</summary>

It turns data into features with variance 1 that are not correlated. One multiplies the centered data with the covariance to the power of -1/2.

</details>
