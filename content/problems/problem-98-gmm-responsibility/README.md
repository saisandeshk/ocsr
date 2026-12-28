---
name: problem-98-gmm-responsibility
title: Everybody belongs a little to every group (Gaussian mixture)
tags: [clustering, probability, expectation-maximization]
difficulty: Advanced
---

## Statement

[K-means](unsupervised-kmeans-assignment) decides: a point halfway between two centers belongs to one of them, and all groups are round and equally wide. A mixture of $K$ normal distributions keeps the doubt. Each group $k$ has a share $\pi_k$ of all points, a mean $\mu_k$ and a covariance matrix $\Sigma_k$, and a point belongs to each group with some probability, its responsibility:

$$r_{nk} = \frac{\pi_k\, p(x_n \mid \mu_k, \Sigma_k)}{\sum_j \pi_j\, p(x_n \mid \mu_j, \Sigma_j)}$$

If you knew the groups, you could compute the responsibilities. If you knew the responsibilities, you could compute the groups. So one does both in turns.

- `responsibilities(X, shares, means, covs)` returns the pair of $r$, `(N, K)`, and the total $\sum_n \log \sum_k \pi_k\, p(x_n \mid \mu_k, \Sigma_k)$, a `float`. It says how well the groups explain the points. `X` is `(N, d)`, `shares` `(K,)`, `means` `(K, d)` and `covs` `(K, d, d)`.
- `groups_from(X, r)` returns the new `shares`, `means` and `covs`. With $N_k = \sum_n r_{nk}$:

$$\pi_k = \frac{N_k}{N} \qquad \mu_k = \frac{1}{N_k} \sum_n r_{nk}\, x_n \qquad \Sigma_k = \frac{1}{N_k} \sum_n r_{nk}\, (x_n - \mu_k)(x_n - \mu_k)^\top$$

`gaussian_log_density(X, mean, cov)` returns $\log p(x_n)$ for all rows, `(N,)`, and is there for you.

### Example

Points around 0 and around 6, and two bad guesses for the groups. After 20 rounds, the groups are found, and the total has risen. The point 3.0 is shared.

```python
rng = np.random.default_rng(0)
X = np.concatenate([rng.normal(0, 1, 300), rng.normal(6, 2, 100)])[:, None]
groups = np.full(2, 0.5), np.array([[2.0], [3.0]]), np.ones((2, 1, 1))
print(round(responsibilities(X, *groups)[1], 1))
for _ in range(20):
    groups = groups_from(X, responsibilities(X, *groups)[0])
print(round(responsibilities(X, *groups)[1], 1))
print(groups[0].round(2), groups[1].ravel().round(2))
three = np.array([[0.0], [3.0], [6.0]])
print(responsibilities(three, *groups)[0].round(2))
```

```text output
-1972.0
-842.4
[0.74 0.26] [-0.07  5.84]
[[1.   0.  ]
 [0.13 0.87]
 [0.   1.  ]]
```

### Rules

- A point can be 1000 standard deviations away from all groups. The densities are all rounded to 0 then, and the responsibilities still have to be right.
- $\Sigma_k$ uses the new mean $\mu_k$. Every $N_k$ is above 0.
- Nothing that is passed in is changed. A loop over the groups is fine, one over the points is not.

### Hints

<details>
<summary>Hint 1: stay with the logarithms</summary>

What is $\log(\pi_k\, p(x_n \mid \ldots))$? With a table of these, $r$ is a softmax of every row. How does a [softmax](seq-attention-softmax-last-axis) avoid numbers that are too large or too small?

</details>

<details>
<summary>Hint 2: the total from the same numbers</summary>

You subtract the largest number of each row before `np.exp`. How does it get back into the logarithm of the sum?

</details>

<details>
<summary>Hint 3: a weighted covariance in one product</summary>

$\sum_n r_n\, a_n a_n^\top$, with the $a_n$ as rows of `A`, is `A.T @ something`. What do the weights do to the rows of the second factor?

</details>

## Theory

### Why the total never falls

Write $\ell$ for the total. For any responsibilities $r$ that add up to 1 for each point, the logarithm of a mean is at least the mean of the logarithms:

$$\ell = \sum_n \log \sum_k r_{nk} \frac{\pi_k p_{nk}}{r_{nk}} \;\ge\; \sum_n \sum_k r_{nk} \log \frac{\pi_k p_{nk}}{r_{nk}}$$

The first function makes both sides equal, because then the fraction is the same for all $k$. The second function finds the groups that make the right side as large as possible with $r$ held fixed. The left side is at least as large as the right one, so it has risen too, or stayed as it was. This is the idea of expectation maximization, EM for short.

It climbs to the nearest hilltop, which need not be the highest. So one starts several times, or with the centers of k-means.

## Explanation

Everything in `responsibilities` happens with logarithms, and the largest one of each row is taken out before `np.exp`. Without this, a far point gives $0 / 0$. That happens in practice at the very first round, when the guesses are bad.

`groups_from` is the mean and the covariance that you know, with weights. If each $r_{nk}$ is 0 or 1, this is k-means with covariance matrices.

There is one real danger. If a group shrinks onto a single point, its covariance goes to 0, its density at this point to infinity, and the total along with it. The formula considers this a perfect solution. Programs add a small number to the diagonal of every $\Sigma_k$ after each round. In scikit-learn's `GaussianMixture`, it is called `reg_covar`.

A mixture also gives a density for every point, so it can say how unusual a point is, and one can draw new points from it. K-means can do neither.

## Afterwards

<details>
<summary>What are the two steps of EM for a mixture of normal distributions?</summary>

From the groups, compute how much each point belongs to each group. From these responsibilities, compute shares, means and covariances anew, with weights.

</details>

<details>
<summary>What does a mixture know that k-means does not?</summary>

How sure the assignment is, and the shape and size of each group. It also gives a density for every point.

</details>

<details>
<summary>How can a mixture fail with a perfect score?</summary>

A group shrinks onto a single point. Its density there goes to infinity. A small number on the diagonal of the covariance prevents it.

</details>
