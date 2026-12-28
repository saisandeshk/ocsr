---
name: manifold-random-projection
title: Throw away 99% of the columns, at random
tags: [math, dimensionality-reduction, random-projection]
difficulty: Intermediate
---

## Statement

Every document is a row of 10,000 numbers, and you want to know which ones are alike. Comparing takes long. PCA would find a shorter form, but it has to look at all data first. There is a method that looks at nothing: multiply the table with a matrix of *random* numbers.

$$Y = X R, \qquad r_{ij} \sim \mathcal{N}\big(0, \tfrac{1}{k}\big)$$

$R$ has $k$ columns, so each row of $Y$ has $k$ numbers. The distances between the rows stay nearly the same. How exact this is depends on $k$, and not on the 10,000.

Write two functions. `X` is $(N, D)$.

`project(X, k, rng)` returns $Y$, $(N, k)$. Draw $R$ as `rng.normal(size=(D, k))`, divided by $\sqrt{k}$.

`stretch(X, Y)` compares all pairs of rows. For each pair, take the distance in `Y` divided by that in `X`. Return the pair of the smallest and the largest of these quotients, as `float`.

### Example

A hundred points with 10,000 columns. With 1000 random mixtures of the columns, no distance is off by more than about 10%. With 10, the picture is ruined.

```python
rng = np.random.default_rng(0)
X = rng.normal(size=(100, 10_000))
for k in (1000, 100, 10):
    low, high = stretch(X, project(X, k, rng))
    print(k, round(low, 2), round(high, 2))
```

```text output
1000 0.91 1.08
100 0.75 1.27
10 0.23 1.93
```

### Rules

- $N \ge 2$, and no two rows of `X` are equal. `X` and `Y` have the same number of rows.
- `k` is at least 1. If it is not, raise a `ValueError`.
- No loop over pairs of rows, and no array of the shape $(N, N, D)$, which would take 800 megabytes in the example.
- `X` is not changed. The tests allow a relative error of `1e-6`.

### Hints

<details>
<summary>Hint 1: all distances at once</summary>

$\lVert a - b \rVert^2 = \lVert a \rVert^2 + \lVert b \rVert^2 - 2\, a \cdot b$. Which matrix holds all dot products of the rows?

</details>

<details>
<summary>Hint 2: each pair once</summary>

The table of all distances also holds that of each row to itself, which is 0. `np.triu_indices(N, k=1)` gives the positions above the diagonal.

</details>

## Theory

### Why a random mixture keeps the length

Let $v$ be the difference of two rows, and $r$ one column of $R$. The number $v \cdot r = \sum_j v_j r_j$ is a sum of independent normal numbers, so it is normal, with the mean 0 and the variance

$$\sum_j v_j^2 \cdot \frac{1}{k} = \frac{\lVert v \rVert^2}{k}$$

So its square is $\lVert v \rVert^2 / k$ *on average*. There are $k$ such columns, and their squares add up to $\lVert v \rVert^2$ on average. The division by $\sqrt{k}$ was made for this.

### Why so few columns are enough

The sum of $k$ independent squares scatters around its mean by about $\sqrt{2 / k}$ of its value. The length, as its root, scatters by half of that, $1 / \sqrt{2k}$. For $k = 1000$ that is 2.2%. The probability of being off by several times as much falls exponentially.

With $N$ points there are about $N^2 / 2$ pairs, and all of them have to turn out well. Since the probability falls so fast, $k$ only has to grow with the *logarithm* of $N$. For a relative error of $\varepsilon$ in all squared distances, about $k = 8 \ln N / \varepsilon^2$ is enough. This is the *Johnson-Lindenstrauss lemma*. $D$ does not occur in it.

## Explanation

In a space with 10,000 axes, there is far more room than 100 points need. That is why a blind choice of directions works. In the plane nobody would dare it.

[PCA](unsupervised-pca-projection) uses the data and is better if they lie near a plane of few dimensions. The random projection promises something for *every* set of points, needs no training, and can be applied to rows that arrive later. Search engines for vectors use it to sort points into buckets.

Plain Gaussian numbers are not the only choice. Random signs $\pm 1$ work as well, and so does a matrix that is mostly 0, which saves time.

Choosing $k$ of the *original* columns at random does not work in general. If two documents differ in a single word, it is likely that this column is thrown away. A mixture contains a little of each column.

## Afterwards

<details>
<summary>On what does the number of columns that a random projection needs depend?</summary>

On the logarithm of the number of points and on the allowed error, as $\ln N / \varepsilon^2$. Not on the original dimension.

</details>

<details>
<summary>Why is the random matrix divided by $\sqrt{k}$?</summary>

Each of the $k$ numbers then contributes $\lVert v \rVert^2 / k$ to the squared length on average, so together they give $\lVert v \rVert^2$.

</details>

<details>
<summary>What does PCA have that a random projection lacks, and the other way round?</summary>

PCA finds the directions that matter in these data. The random projection needs no look at the data and works for all of them, with a known error.

</details>
