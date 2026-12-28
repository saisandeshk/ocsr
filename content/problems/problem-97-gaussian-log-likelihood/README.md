---
name: problem-97-gaussian-log-likelihood
title: "How far is far, if the columns belong together? (Mahalanobis)"
tags: [probability, normal-distribution, linear-algebra, anomaly-detection]
difficulty: Intermediate
---

## Statement

A person of 190 cm is not unusual, and neither is one of 50 kg. Both at once is. To notice this, distances have to be measured in the units in which the data really spreads, and along its slant. With the mean $\mu$ and the covariance matrix $\Sigma$ of the data, this distance is

$$D(x) = \sqrt{(x - \mu)^\top \Sigma^{-1} (x - \mu)}$$

It is called the Mahalanobis distance: 3 means three standard deviations away, whatever the direction. The bell curve in $d$ dimensions is made from it. The logarithm of its height is

$$\log p(x) = -\frac{1}{2} \Big( D(x)^2 + \log \det \Sigma + d \log 2\pi \Big)$$

- `spread_distance(X, mean, cov)` returns $D$ for each row of `X`. `X` is `(N, d)`, `mean` is `(d,)`, `cov` is `(d, d)`, and the result `(N,)`.
- `gaussian_log_density(X, mean, cov)` returns $\log p$ for each row, `(N,)`.

### Example

Height and weight belong together. The first person is 14 cm above the mean and 16 kg heavier. The second one is 14 cm above the mean and 16 kg lighter, and that is far stranger.

```python
mean = np.array([176.0, 77.0])
cov = np.array([[49.0, 45.0], [45.0, 100.0]])
X = np.array([[190.0, 93.0], [190.0, 61.0]])
print(spread_distance(X, mean, cov).round(2))
print(gaussian_log_density(X, mean, cov).round(2))
```

```text output
[2.04 4.27]
[ -7.9  -14.92]
```

### Rules

- `cov` is symmetric and all of its eigenvalues are above 0.
- It has to work with 500 columns. A determinant of $0.01^{500}$ is 0 for a `float`, and its logarithm is not.
- No loop over the rows.

### Hints

<details>
<summary>Hint 1: undo the slant first</summary>

A symmetric matrix like this can be written as $\Sigma = L L^\top$ with a triangular $L$, by `np.linalg.cholesky`. Put this into $D^2$. What is $D$, if $z$ solves $L z = x - \mu$?

</details>

<details>
<summary>Hint 2: the determinant of a triangle</summary>

It is the product of the diagonal. What is the logarithm of a product? And how does the determinant of $\Sigma$ follow from the one of $L$?

</details>

<details>
<summary>Hint 3: many right sides at once</summary>

`np.linalg.solve(L, B)` solves for each column of `B`. Do your points stand in rows or in columns?

</details>

## Explanation

With $\Sigma = LL^\top$, the distance becomes an ordinary one: $D^2 = \lVert z \rVert^2$ with $Lz = x - \mu$. The matrix $L^{-1}$ takes the slanted cloud and makes it round, with a standard deviation of 1 in every direction. In this picture, far is far.

$L$ also gives the determinant for free. $\det \Sigma = (\prod L_{ii})^2$, so $\log \det \Sigma = 2 \sum \log L_{ii}$. The sum of the logarithms is harmless, where the product would be rounded to 0 or run into infinity. `np.linalg.slogdet` does the same from another decomposition.

Never compute the inverse for this. Solving a system is faster and [loses fewer digits](numpy-inverse-and-determinant). If the Cholesky decomposition fails, that is useful news: the matrix is not a covariance matrix that belongs to $d$ independent columns. Usually there are fewer rows than columns, or one column is a sum of others. Adding a small number to the diagonal helps.

For data that follows a bell curve, $D^2$ has the mean $d$. With 100 columns, a normal point is about 10 away from the mean, and a point close to the mean would be a sensation. So compare $D$ with the distances of other points, and not with 3.

## Afterwards

<details>
<summary>What does the Mahalanobis distance measure?</summary>

The distance from the mean in standard deviations, along the slant of the data. A combination that never occurs is far away, even if each number alone is usual.

</details>

<details>
<summary>How do you compute the logarithm of a determinant that is too small for a float?</summary>

From the Cholesky decomposition: twice the sum of the logarithms of the diagonal. The determinant itself is never computed.

</details>
