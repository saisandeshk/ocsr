---
name: problem-100-pca-covariance
title: The risk of a mix
tags: [math, statistics, covariance]
difficulty: Intermediate
---

## Statement

Two shares go up and down by 2% a day. Put half of your money into each, and the mix moves less than either. How much less depends on whether they fall on the same days. All that is needed to know the risk of *every* mix stands in one table, the *covariance matrix*:

$$c_{ij} = \frac{1}{N - 1} \sum_{n=1}^{N} (x_{ni} - \mu_i)(x_{nj} - \mu_j)$$

$x_{ni}$ is the gain of share $i$ on day $n$, and $\mu_i$ its mean. The diagonal holds the variances. A mix with the weights $w$ has the variance $w^\top C w$.

Write two functions.

`covariance(X)` returns $C$, $(D, D)$, for a table `X` of shape $(N, D)$ with a day in each row.

`risk(C, w)` returns the standard deviation of the mix with the weights `w`, $(D,)$, as a `float`. It gets only the matrix, not the days.

### Example

The first two shares rise and fall together, and the third one goes the other way. Mixing the first two helps little. Mixing the first and the third helps a lot.

```python
X = np.array([[2, 1, -1], [-2, -2, 1], [1, 2, 0], [-1, -1, 2]])
C = covariance(X)
print(C.round(2))
for w in ([1, 0, 0], [0.5, 0.5, 0], [0.5, 0, 0.5]):
    print(w, round(risk(C, np.array(w)), 2))
```

```text output
[[ 3.33  3.   -2.  ]
 [ 3.    3.33 -1.67]
 [-2.   -1.67  1.67]]
[1, 0, 0] 1.83
[0.5, 0.5, 0] 1.78
[0.5, 0, 0.5] 0.5
```

### Rules

- Divide by $N - 1$. $N$ is at least 2.
- Use no loop in Python, and neither `np.cov` nor `np.std`.
- For a mix without any risk, rounding can give something like $-10^{-18}$ for the variance. The risk is then 0 and not `nan`.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: all pairs in one product</summary>

The sum over $n$ multiplies two columns of the centered table entry by entry. Which matrix product does this for all pairs of columns, and gives $(D, D)$?

</details>

<details>
<summary>Hint 2: from the variance to the risk</summary>

$w^\top C w$ is a number. In which order do you multiply, and what has the unit of a gain, the variance or its root?

</details>

## Theory

### Why one matrix knows all mixes

The gain of the mix on day $n$ is $\sum_i w_i x_{ni}$. Its distance from its own mean is $\sum_i w_i (x_{ni} - \mu_i)$. Squared, summed up and divided:

$$\frac{1}{N-1} \sum_n \Big( \sum_i w_i (x_{ni} - \mu_i) \Big)^2 = \sum_i \sum_j w_i w_j\, c_{ij} = w^\top C w$$

The days have dropped out. A table with ten years of prices is no longer needed once its covariance is known.

### Why mixing helps

For two shares with the same variance $\sigma^2$ and halves of each, this is $\frac{1}{4}(\sigma^2 + 2c + \sigma^2) = \frac{1}{2}(\sigma^2 + c)$. If they are independent, $c = 0$, and the variance is halved. If they always move together, $c = \sigma^2$, and nothing is gained. If they always move against each other, $c = -\sigma^2$, and the risk is gone.

## Explanation

With the centered table $Z$, the matrix is $\frac{1}{N-1} Z^\top Z$. Forgetting to center gives large numbers everywhere if the columns are far from 0. Dividing by $N$ gives a value that is a little too small on average, since the mean was taken from the same days.

The variance $w^\top C w$ is never negative for a matrix that comes from data. If one is typed in by hand, it can be. [Cholesky](math-positive-definite-matrices) finds this out.

For $w$ of length 1, $w^\top C w$ is the spread of the data along the direction $w$. The direction with the largest one is the first [principal component](unsupervised-pca-projection). So the same formula measures the risk of money and the spread of a cloud of points.

## Afterwards

<details>
<summary>What stands in the covariance matrix, on the diagonal and beside it?</summary>

The variance of each feature, and for each pair how much they move together.

</details>

<details>
<summary>A mix of features has the weights $w$. What is its variance?</summary>

$w^\top C w$. The data themselves are not needed any more.

</details>

<details>
<summary>When does mixing two things with the same variance not lower the risk?</summary>

When they always move together, so that their covariance equals the variance.

</details>
