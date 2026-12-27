---
name: manifold-pca-explained-variance-ratio
title: How many directions are enough?
tags: [machine-learning, pca]
difficulty: Beginner
---

## Statement

[PCA](unsupervised-pca-projection) sorts the directions by how much the data vary along them. To decide how many to keep, look at their shares: which part of the total variance lies along the first direction, which along the second, and so on.

Write `explained_variance_ratio(X)`. `X` is $(N, D)$. Return the share of each direction, from the largest to the smallest. There are as many shares as the smaller one of $N$ and $D$, and they add up to 1.

### Example

Three features. The second one is always half of the first, so it adds nothing. Two directions hold everything.

```python
rng = np.random.default_rng(0)
a, b = rng.normal(size=200), rng.normal(size=200)
X = np.column_stack([4 * a, 2 * a, 2 * b])
shares = explained_variance_ratio(X)
print(shares.round(3), np.cumsum(shares).round(3))
```

```text output
[0.816 0.184 0.   ] [0.816 1.    1.   ]
```

### Rules

- With fewer than two rows there is no variance: raise a `ValueError`.
- If all rows are the same, the total is 0. Return a share of 0 for each direction.
- `X` is not changed.

### Hints

<details>
<summary>Hint 1: you need only one of the three pieces</summary>

`np.linalg.svd(centered, compute_uv=False)` returns the singular values and nothing else, sorted already.

</details>

<details>
<summary>Hint 2: does the N - 1 matter?</summary>

The variances are $s^2 / (N - 1)$. What happens to this factor in a share?

</details>

## Theory

### Where the total comes from

Turning the axes changes no distance, and so it does not change the sum of the squared distances from the middle. The variances along the new axes add up to the same number as the variances of the old features. So the total is known before any PCA, and each direction takes its part of it.

### Reading the shares

Add them up from the front and look where the sum reaches 0.9 or 0.95. For the small pictures of digits in scikit-learn, with 64 pixels each, 29 directions hold 95%. Another way is to look for the bend at which the shares stop falling quickly.

Both answer the question "how much of the variance is kept", and not "how much of what I need". Whether 95% are enough for your purpose is something that only the next step can tell, for instance the errors of the model that works with the reduced data.

## Explanation

The factor $\frac{1}{N-1}$ stands above and below the line and cancels. Without subtracting the mean, the first share would be nearly 1 for any data far from 0, and it would look as if one direction were enough. This is a mistake that gives a pleasant result, and those stay in place for a long time.

One feature with large numbers dominates the shares for the same reason. The shares of data in which one column is in euros and the others are between 0 and 1 say something about the euros only.

In scikit-learn the shares are in `PCA().fit(X).explained_variance_ratio_`. `PCA(n_components=0.95)` keeps as many directions as it takes to get to 95%.

## Afterwards

<details>
<summary>The first two directions of a PCA hold 97% of the variance. What does this mean, and what does it not?</summary>

The data nearly lie in a plane, and two coordinates describe them with little error. It does not mean that the two hold 97% of what you want to predict.

</details>

<details>
<summary>The first direction of a PCA has a share of 0.999. What do you check?</summary>

Whether the mean was subtracted, and whether one feature has much larger numbers than all others.

</details>
