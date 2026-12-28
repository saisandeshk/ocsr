---
name: unsupervised-fuzzy-c-means
title: Half a member of each group, and far from both (fuzzy c-means)
tags: [clustering]
difficulty: Intermediate
---

## Statement

[K-means](unsupervised-kmeans-assignment) gives each point to one group. A tumor on a scan has no sharp edge, and a customer can be half a gamer and half a reader. *Fuzzy c-means* gives each point a membership in each group, a number between 0 and 1, and all memberships of a point add up to 1.

With the squared distance $d_{nk} = \lVert x_n - c_k \rVert^2$ and the *fuzzifier* $m > 1$, two steps take turns:

$$u_{nk} = \frac{d_{nk}^{-1/(m-1)}}{\sum_j d_{nj}^{-1/(m-1)}}, \qquad c_k = \frac{\sum_n u_{nk}^m\, x_n}{\sum_n u_{nk}^m}$$

- `memberships(X, centers, m=2.0)` returns $u$, $(N, K)$. `X` is $(N, D)$ and `centers` is $(K, D)$.
- `fuzzy_c_means(X, centers, m=2.0, rounds=100)` begins with the given centers, does both steps `rounds` times, and returns `(centers, u)`, where `u` are the memberships for the centers that are returned.

### Example

Two heaps around $(0, 0)$ and $(6, 0)$, a point exactly between them, and one that is 60 away from both. The last two have the same memberships. Then two heaps that are 8 apart, with more and more columns of noise: how far apart are the centers that are found?

```python
rng = np.random.default_rng(0)
heaps = np.repeat([[0.0, 0.0], [6.0, 0.0]], 30, axis=0) + rng.normal(size=(60, 2))
X = np.vstack([heaps, [[3.0, 0.0], [3.0, 60.0]]])
centers, u = fuzzy_c_means(X, X[[0, 30]])
print(centers.round(1).tolist(), u[[0, 30, 60, 61]].round(2).tolist())
for D in (2, 10, 100):
    X = rng.normal(size=(200, D))
    X[:100, 0] += 8
    centers, _ = fuzzy_c_means(X, X[[0, 199]])
    print(D, np.linalg.norm(centers[0] - centers[1]).round(1))
```

```text output
[[-0.0, 0.8], [6.1, 0.7]] [[0.98, 0.02], [0.09, 0.91], [0.5, 0.5], [0.5, 0.5]]
2 7.8
10 7.8
100 0.0
```

### Rules

- A point that lies exactly on a center has the membership 1 there. If it lies on several equal centers, it is divided equally among them. No warnings from NumPy.
- $m$ can be close to 1, such as 1.01. Then the powers are huge, and the result must still be right.
- With 0 rounds, the given centers are returned, with their memberships. If $m \le 1$, raise a `ValueError`.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: ratios instead of powers</summary>

All memberships of a point stay the same if you multiply its distances by a common factor. Divide each row by its smallest distance first. Then the largest power is 1, and nothing can overflow.

</details>

<details>
<summary>Hint 2: a point on a center</summary>

If the smallest distance is 0, the division fails. Treat these rows on their own: which of their distances are 0, and how many?

</details>

## Theory

### Where the formula comes from

The method makes the sum $\sum_{n,k} u_{nk}^m\, d_{nk}$ as small as it can be, under the condition that each row of $u$ adds up to 1. With $m = 1$, the best thing would be to give each point entirely to its nearest center, and that is k-means. With $m > 1$, the last bit of a membership is more expensive than the first one, so it pays to spread. Setting the slope to 0, with a multiplier for the condition, gives $u_{nk}^{m-1} d_{nk} = \text{const}$, and this is the formula.

For $m$ close to 1 it becomes hard, and for large $m$ all memberships go to $1/K$.

### Why the far point has two halves

The memberships of a point depend only on the *ratio* of its distances. A point at (3, 0) and one at (3, 60) are both equally far from both centers. So both are half a member of each group, though the second one belongs to neither. The condition that everything adds up to 1 leaves no way to say "neither".

## Explanation

The far point is not only odd to look at. With $u^m = 0.25$ it pulls at both centers from a distance of 60, as strongly as fifteen points of the heap from a distance of 1. In the example, both centers have moved up by nearly 1. A mixture of [normal distributions](problem-98-gmm-responsibility) has the same condition and suffers less, because its groups can become wider. In *possibilistic* versions the condition is dropped, or one adds an extra group for noise.

The last lines show something worse. With 100 columns, both centers end up at the same place. The noise in the columns makes all distances nearly equal, so all memberships are close to one half, and each center becomes the mean of everything. K-means has no trouble with the same data. The remedies are a smaller $m$, about 1.1, or [fewer columns](unsupervised-pca-projection) beforehand.

So a membership is not a probability. It says how the distances compare, and not how likely something is.

## Afterwards

<details>
<summary>What does a membership of one half in two groups tell you?</summary>

That the point is equally far from both. It may lie between them, or far away from both.

</details>

<details>
<summary>What does the fuzzifier do?</summary>

Close to 1, the memberships are nearly 0 or 1, as in k-means. The larger it is, the more equal they become.

</details>

<details>
<summary>What happens with many noisy columns?</summary>

All distances are nearly the same, all memberships become equal, and the centers meet in the middle of the data.

</details>
