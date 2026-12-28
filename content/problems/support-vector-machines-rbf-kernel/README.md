---
name: support-vector-machines-rbf-kernel
title: How far does a point see? (RBF kernel)
tags: [svm, kernels, classification]
difficulty: Intermediate
---

## Statement

How similar are two points? The RBF kernel says 1 if they are the same, and less the farther they are apart:

$$k(x, z) = e^{-\gamma \lVert x - z \rVert^2}$$

$\gamma$ decides what "far" means. Its reach is about $1/\sqrt{\gamma}$: beyond that, a point hardly sees another. A value that is right for two columns is hopelessly wrong for two thousand, because a distance grows with the number of columns. This is the most common way to get a useless kernel machine.

- `rbf_kernel(X, Z, gamma)` returns $k$ for all pairs of rows. `X` is $(N, D)$, `Z` is $(M, D)$, and the result is $(N, M)$.
- `scale_gamma(X)` returns a good first guess as a `float`: $\frac{1}{D \cdot v}$, where $v$ is the variance of *all* numbers in the table `X` together.
- `classify(X, y, X_new, gamma)` is a small classifier. Each training row votes for its class with its similarity to the new row, and the class with the larger sum wins. `y` is $(N,)$ with 0 and 1. The result is $(M,)$, whole numbers.

### Example

Two heaps that lie 6 apart in the first column. All other columns are noise. With $\gamma = 1$ and 2000 columns, all similarities are rounded to 0, and the classifier says 0 to everybody.

```python
rng = np.random.default_rng(0)
y = np.repeat([0, 1], 100)
for D in (2, 200, 2000):
    X, X_new = rng.normal(size=(2, 200, D))
    X[:, 0] += 6 * y
    X_new[:, 0] += 6 * y
    for gamma in (1.0, scale_gamma(X)):
        right = (classify(X, y, X_new, gamma) == y).mean()
        K = rbf_kernel(X_new, X, gamma)
        print(D, round(gamma, 5), right, f"{K.mean():.1e}")
```

```text output
2 1.0 1.0 1.0e-01
2 0.06689 1.0 4.5e-01
200 1.0 0.935 3.4e-119
200 0.0046 0.99 1.5e-01
2000 1.0 0.5 0.0e+00
2000 0.00049 0.98 1.4e-01
```

### Rules

- No result is above 1, also for two equal points far away from 0, where rounding can make a squared distance negative.
- Do not build an array of the shape $(N, M, D)$, which would fill the memory. No loops over the rows either.
- If both classes have the same sum, the answer is 0.
- The numbers in `X` are not all equal. Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: distances from dot products</summary>

$\lVert x - z \rVert^2 = \lVert x \rVert^2 + \lVert z \rVert^2 - 2\, x \cdot z$. The first two are one number for each row, and the last one is a matrix product. Which shapes make them fit together?

</details>

<details>
<summary>Hint 2: votes as a product</summary>

The sum of the votes for class 1 is `K @ y`, if `K` has a row for each new point. What is it for class 0?

</details>

## Theory

### Why distances grow with the columns

Let two rows be independent, with columns of the variance $v$. In each column, the expected squared difference is $2v$. The sum over $D$ columns is $2Dv$. With $\gamma = \frac{1}{Dv}$ the exponent is therefore about $-2$ for two random rows, whatever $D$ is. The similarities then lie around 0.1, and there is room below and above. With $\gamma = 1$ and $D = 2000$, the exponent is $-4000$, and $e^{-4000}$ is 0 for a computer.

### Too large and too small

If $\gamma$ is very large, each point sees only itself. A support vector machine then learns its training rows by heart, and says the same everywhere else. If $\gamma$ is very small, everybody sees everybody, all similarities are close to 1, and what is left is nearly a straight border.

## Explanation

In the worst case nothing crashes. A table of zeros is a valid table, and the classifier answers. The accuracy on the training rows is even perfect, since each point sees itself. Whoever looks at the training error alone does not notice.

The mean of the kernel in the last column of the example is a good test: if it is close to 0 or close to 1, $\gamma$ is wrong. `gamma="scale"` is the default of `SVC` in scikit-learn since version 0.22, and it is exactly this formula. Before that it was $1/D$, which is only right for columns with the variance 1. It is a first guess. The good value is found by trying factors of 3 or 10 around it.

`scale_gamma` takes one variance for the whole table. If one column holds incomes and another one ages, the incomes alone decide. So the columns are [scaled](math-feature-scaling) first.

The kernel belongs to a space with infinitely many columns: $e^{2 \gamma x \cdot z}$ is a sum of all [polynomial kernels](support-vector-machines-polynomial-kernel), with factors that fall quickly.

## Afterwards

<details>
<summary>What happens with gamma = 1 in a thousand dimensions?</summary>

Squared distances are in the thousands there, so all similarities are 0. No point sees another one.

</details>

<details>
<summary>By which rule does scikit-learn choose gamma, and why does the number of columns appear in it?</summary>

$1 / (D \cdot \text{variance})$. The squared distance of two rows grows in proportion to $D$, and this keeps the exponent at about $-2$.

</details>

<details>
<summary>How does a too large gamma look on the training rows, and how on new ones?</summary>

Perfect on the training rows, since each sees itself. On new rows it is no better than guessing.

</details>
