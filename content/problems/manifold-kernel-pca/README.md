---
name: manifold-kernel-pca
title: The axis from the inside to the outside (kernel PCA)
tags: [dimensionality-reduction, kernels, pca]
difficulty: Advanced
---

## Statement

[PCA](unsupervised-pca-projection) finds straight axes. For a heap with a ring around it, no straight axis says what matters: how far inside a point is. *Kernel PCA* does PCA in the large space of a [kernel](support-vector-machines-polynomial-kernel), in which bent things become straight. As always with kernels, it needs only the table $K$ of all pairs.

PCA needs centered data. The points of the large space cannot be seen, and yet they can be centered:

$$\tilde K_{ij} = K_{ij} - \text{mean of row } i - \text{mean of column } j + \text{mean of all}$$

With the eigenvalues $\lambda_m$ and eigenvectors $v_m$ of $\tilde K$, from the largest on, the coordinate $m$ of a point is $\sum_j \tilde K_{ij}\, a_{jm}$ with $a_{jm} = v_{jm} / \sqrt{\lambda_m}$.

- `kernel_pca_fit(K, k)` returns $a$, $(N, k)$, from the table of the training points, $(N, N)$.
- `kernel_pca_transform(K_new, K, a)` returns the coordinates of $M$ new points, $(M, k)$. `K_new` is $(M, N)$, the kernel of each new point with each *training* point. These points must be centered with the means of the *training* data: the means of the columns, and the mean of all, are those of `K`.

### Example

A heap and a ring. For each method, take the first coordinate, and look how well a single threshold on it separates the two. Then the same for new points, one at a time.

```python
def points(rng, n=60):
    angle = rng.uniform(0, 2 * np.pi, 2 * n)
    radius = np.repeat([1, 4], n) + 0.1 * rng.normal(size=2 * n)
    return radius[:, None] * np.column_stack([np.cos(angle), np.sin(angle)])

def best_cut(y, ring=np.repeat([False, True], 60)):
    return max(max(np.mean((y > t) == ring), np.mean((y <= t) == ring)) for t in y)

rng = np.random.default_rng(0)
X, X_new = points(rng), points(rng)
rbf = lambda A, B: np.exp(-0.1 * ((A[:, None] - B) ** 2).sum(axis=2))
for name, kernel in (("straight", lambda A, B: A @ B.T), ("rbf", rbf)):
    K = kernel(X, X)
    a = kernel_pca_fit(K, 1)
    new = [kernel_pca_transform(kernel(x[None], X), K, a)[0, 0] for x in X_new]
    y = kernel_pca_transform(K, K, a)[:, 0]
    print(name, round(best_cut(y), 2), round(best_cut(np.array(new)), 2))
```

```text output
straight 0.75 0.71
rbf 1.0 1.0
```

### Rules

- The first $k$ eigenvalues are clearly above 0 in all tests.
- The sign of a coordinate is arbitrary. The tests do not look at it.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: which means for a new point?</summary>

In the formula, $j$ always stands for a training point. The mean of the row of a new point goes over the training points and can be computed from `K_new`. The mean of column $j$ goes over all *training* points $i$. In which table do these stand?

</details>

<details>
<summary>Hint 2: once for both</summary>

If you put `K` in the place of `K_new`, the centering for new points is that of the training points. So `kernel_pca_fit` needs no formula of its own.

</details>

## Theory

### Why the centering works

Let $\phi_i$ be the points of the large space and $\bar\phi$ their mean. Then

$$(\phi_i - \bar\phi) \cdot (\phi_j - \bar\phi) = \phi_i \cdot \phi_j - \phi_i \cdot \bar\phi - \bar\phi \cdot \phi_j + \bar\phi \cdot \bar\phi$$

$\phi_i \cdot \bar\phi$ is the mean of the $\phi_i \cdot \phi_j$ over $j$, so the mean of a row of $K$. The others go the same way. No $\phi$ has to be known.

### Where the root in the denominator comes from

An axis of the PCA is a mix of the points, $u = \sum_j a_j (\phi_j - \bar\phi)$. Its squared length is $a^\top \tilde K a$. With $a = c\, v$ for an eigenvector $v$, that is $c^2 \lambda$. For the length 1, $c = 1/\sqrt{\lambda}$. The coordinate of a point on this axis is then its dot product with $u$, which is the sum in the statement.

## Explanation

The classic mistake shows only with new points. Whoever centers `K_new` with *its own* means gets a wrong result, and for a single new point it is always exactly 0. That is why the example transforms the points one by one. It is the same mistake as [scaling the test data with its own mean](evaluation-standard-scaler-no-leakage).

With the plain dot product as the kernel, the coordinates are those of ordinary PCA. That is useful if there are more columns than rows: the table is $(N, N)$, however many columns there are.

As with every kernel, $\gamma$ decides. If it is very large, each point sees only itself, $\tilde K$ is nearly the identity, all eigenvalues are the same, and the axes are an accident. If it is very small, the method becomes ordinary PCA.

There is a price for the bent axes. In ordinary PCA one can go back from the coordinates to the data. Here, a point of the large space usually belongs to no point of the original one. One has to search for the closest one, which `KernelPCA` in scikit-learn offers as an option.

## Afterwards

<details>
<summary>How do you center points that you cannot see?</summary>

Subtract the row means and the column means from the table of their dot products, and add the total mean.

</details>

<details>
<summary>With which means are new points centered?</summary>

With those of the training points. A single new point that is centered with its own mean becomes 0.

</details>

<details>
<summary>What does kernel PCA give with the plain dot product?</summary>

Ordinary PCA, computed from an $(N, N)$ table instead of the columns.

</details>
