---
name: classification-lda
title: The nearest center, measured in the right units (LDA)
tags: [machine-learning, classification, linear-algebra]
difficulty: Advanced
---

## Statement

The shortest idea for a classifier: take the mean of each class, and give a new point to the nearest one. It fails as soon as the columns belong together. If height and weight rise together, all classes are long slanted clouds, and a point can lie close to the wrong center and still clearly outside of its cloud.

*Linear discriminant analysis* (LDA) measures the distance along the cloud. It assumes that each class $k$ is a normal distribution with its own mean $\mu_k$ and that all classes have the *same* covariance matrix $\Sigma$. The score of a point $x$ for class $k$ is

$$s_k(x) = x^\top \Sigma^{-1} \mu_k - \frac{1}{2}\, \mu_k^\top \Sigma^{-1} \mu_k + \ln \pi_k$$

with the share $\pi_k$ of the class among the training rows. The class with the largest score wins.

`X` is $(N, D)$, and `y` is $(N,)$ with the labels $0$ to $K - 1$.

- `lda_fit(X, y)` returns `(means, cov, shares)` with the shapes $(K, D)$, $(D, D)$ and $(K,)$. The common covariance matrix is made from the distances of all rows to the mean of *their own* class:

$$\Sigma = \frac{1}{N - K} \sum_{n} (x_n - \mu_{y_n})(x_n - \mu_{y_n})^\top$$

- `lda_scores(X, means, cov, shares)` returns the score of each row for each class, $(N, K)$.

### Example

Two columns that rise together, and two classes, one shifted a little to the right. The nearest center is right for two of three rows.

```python
rng = np.random.default_rng(0)
y = np.repeat([0, 1], 200)
both = rng.normal(size=400)
X = np.column_stack([both + y, both]) + 0.2 * rng.normal(size=(400, 2))
means, cov, shares = lda_fit(X, y)
nearest = ((X[:, None] - means) ** 2).sum(axis=2).argmin(axis=1)
answers = lda_scores(X, means, cov, shares).argmax(axis=1)
print((nearest == y).mean(), (answers == y).mean())
print(means.round(2), cov.round(2), sep="\n")
```

```text output
0.66 0.965
[[ 0.01  0.02]
 [ 0.9  -0.09]]
[[1.05 1.  ]
 [1.   1.03]]
```

### Rules

- Every label from $0$ to $K - 1$ comes up, and $N > K$. `cov` can be inverted.
- No loop over the rows.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: the mean of its own class for each row</summary>

`means[y]` has the shape $(N, D)$: in row $n$ stands the mean of the class of row $n$. What is left after you subtract it from `X`?

</details>

<details>
<summary>Hint 2: one system of equations</summary>

All scores need $\Sigma^{-1} \mu_k$. `np.linalg.solve(cov, means.T)` gives them for all classes at once, as columns. What is its shape, and what comes out if you multiply `X` with it?

</details>

<details>
<summary>Hint 3: the middle term</summary>

$\mu_k^\top \Sigma^{-1} \mu_k$ is one number for each class: multiply `means.T` with the solution, number by number, and add up each column.

</details>

## Theory

### Where the square goes

The logarithm of a normal density is $-\frac{1}{2}(x - \mu_k)^\top \Sigma^{-1} (x - \mu_k)$ plus a constant that is the same for all classes. This is the [Mahalanobis distance](problem-97-gaussian-log-likelihood), squared: the distance in units of the spread. Multiplied out, it is

$$-\frac{1}{2} x^\top \Sigma^{-1} x + x^\top \Sigma^{-1} \mu_k - \frac{1}{2} \mu_k^\top \Sigma^{-1} \mu_k$$

The first term is the same for every class, because they share $\Sigma$, and can be left out. What remains is linear in $x$. So the borders between the classes are straight lines. If each class had a matrix of its own, the term would stay, and the borders would be curves. That method is called *quadratic* discriminant analysis.

### Why the logarithm of the share is added

By [Bayes' rule](problem-19-bayes-posterior), the probability of a class is its density times its share. If one class is a hundred times as frequent, a point must fit a hundred times better into the rare one before that is the better guess. The border moves toward the rare class.

## Explanation

The softmax of the scores gives probabilities, so LDA and logistic regression end with the same kind of formula. They get there on different ways. Logistic regression looks for the weights that make the labels likely. LDA describes the clouds and computes the weights from that, without any training loop. If the clouds are normal, LDA needs fewer rows for the same quality. If they are not, or if a few rows lie far outside, logistic regression is the safer choice, because LDA takes these rows into its means and into $\Sigma$.

One mistake is common: to compute $\Sigma$ as the covariance of all rows with the common mean. Then the distances *between* the classes are counted as spread inside them, and the direction that separates the classes best looks like the noisiest one.

With more columns than rows, $\Sigma$ cannot be inverted. Then one adds a multiple of the identity to it, which is the `shrinkage` in scikit-learn's `LinearDiscriminantAnalysis`. That class divides by $N$ instead of $N - K$, so its probabilities differ a little from yours.

The method is from 1936. Ronald Fisher used it to tell apart three kinds of irises by the size of their leaves, and the data set is in use to this day.

## Afterwards

<details>
<summary>When is the nearest center the wrong class, though the classes are well separated?</summary>

When the columns belong together or have different spreads. The clouds are then long, and distances have to be measured in units of the spread along each direction.

</details>

<details>
<summary>Why are the borders of LDA straight?</summary>

All classes share one covariance matrix. The term with the square of $x$ is the same for all of them and cancels.

</details>

<details>
<summary>From which distances is the common covariance matrix made?</summary>

From those of each row to the mean of its own class, and not to the mean of all rows.

</details>
