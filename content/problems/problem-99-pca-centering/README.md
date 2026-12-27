---
name: problem-99-pca-centering
title: What happens if you forget the mean
tags: [math, pca, statistics]
difficulty: Beginner
---

## Statement

*Principal component analysis* asks in which direction data are spread out most. Its first step is to subtract the mean of each feature, and it is the step that people forget. No error comes up, and the answer is about something else: not how the data vary, but where they lie.

Write `first_direction(X, center=True)`. `X` is $(N, D)$ with an example in each row. Return the vector $v$ of length 1, $(D,)$, for which

$$\sum_{n=1}^{N} (x_n \cdot v)^2$$

is largest. With `center=True`, the mean of each column is subtracted from `X` first. With `center=False`, the rows are taken as they are.

This $v$ is the eigenvector of $X^\top X$ with the largest eigenvalue.

### Example

Points along a line that falls, far away from zero. With the mean subtracted, the direction is that of the line. Without, it points from zero to the middle of the points.

```python
t = np.linspace(-1, 1, 21)
X = np.column_stack([10 + t, 10 - t])
print(first_direction(X).round(3))
print(first_direction(X, center=False).round(3))
```

```text output
[ 0.707 -0.707]
[0.707 0.707]
```

### Rules

- A direction and its opposite are equally good. Return the one whose entry with the largest absolute value is positive. If several are equally large up to `1e-9`, the first of them is positive.
- `np.linalg.eigh` is allowed. It returns the eigenvalues in increasing order, and the vectors in the columns.
- `X` may hold whole numbers, and is not changed.

### Hints

<details>
<summary>Hint 1: which mean?</summary>

One number for each feature, taken over all examples. Along which axis is that? With a table that is not square, a wrong axis shows at once.

</details>

<details>
<summary>Hint 2: which vector?</summary>

`eigh` sorts upwards. At which end does the largest eigenvalue stand, and is its vector a row or a column?

</details>

## Theory

### Why the sum becomes a matrix

$x_n \cdot v$ is entry $n$ of $Xv$, so the sum is $\lVert X v \rVert^2 = v^\top X^\top X v$. For a symmetric matrix, this is largest for the eigenvector with the largest eigenvalue, and the value there is that eigenvalue.

### Where the mean goes

Write every row as the mean $\mu$ plus a rest $r_n$. The rests add up to 0, so the mixed terms vanish:

$$\sum_n (x_n \cdot v)^2 = N\, (\mu \cdot v)^2 + \sum_n (r_n \cdot v)^2$$

The second part is the spread that one is looking for. The first one says only where the data lie, and it grows with the square of the distance from zero. In the example it is about 270 times as large as the second one at its best. So it wins, and $v$ points to the mean.

## Explanation

Temperatures in Kelvin, years, the brightness of pixels: most data lie far away from zero. The mistake then gives a first direction that "explains 99% of everything" and is nothing but the mean.

`X - X.mean(axis=0)` makes a new array. `X -= …` would change the table of the caller, and fails for whole numbers.

Subtracting the mean is not a law of nature. For counts of words in texts, one often leaves it out, since zero has a meaning there and the table would lose all its zeros, and with them the short way to store it. The method then has another name, *latent semantic analysis*, and its first direction is indeed close to the mean.

New data are centered with the mean of the training data, not with their own. [Projecting on the directions](unsupervised-pca-projection) shows why.

## Afterwards

<details>
<summary>What does the first principal direction show if nobody has subtracted the mean?</summary>

Roughly the direction from zero to the middle of the data. It says where they lie and not how they vary.

</details>

<details>
<summary>How do you split the mean of the squares of a feature?</summary>

Into the square of the mean and the variance.

</details>

<details>
<summary>Of which matrix is the first principal direction an eigenvector?</summary>

Of $X^\top X$ with the centered $X$, or of the covariance matrix, which is the same up to a factor. It belongs to the largest eigenvalue.

</details>
