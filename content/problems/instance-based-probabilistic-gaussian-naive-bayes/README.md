---
name: instance-based-probabilistic-gaussian-naive-bayes
title: The same center, and yet two classes (Gaussian naive Bayes)
tags: [classification, probability, normal-distribution]
difficulty: Intermediate
---

## Statement

A machine that works vibrates a little around 0. One that is about to break vibrates around 0 as well, only more. The two classes have the same mean in every column, so no [center](instance-based-probabilistic-nearest-centroid) and no straight line can tell them apart. *Gaussian naive Bayes* can. For each class and each column it remembers two numbers, the mean and the variance, and asks how likely a new row is under each class.

The columns count as independent within a class, so the logarithms of their normal densities are added up:

$$\ln p(x \mid k) = \sum_{d=1}^{D} \left( -\frac{1}{2} \ln (2 \pi v_{kd}) - \frac{(x_d - \mu_{kd})^2}{2 v_{kd}} \right)$$

- `gaussian_log_likelihood(x, mean, variance)` returns this sum for *one* row, as a `float`. All three have the shape $(D,)$.
- `gaussian_nb_fit(X, y)` returns `(shares, means, variances)` with the shapes $(K,)$, $(K, D)$ and $(K, D)$. `X` is $(N, D)$, and `y` is $(N,)$ with the classes $0$ to $K - 1$.
- `gaussian_nb_predict(X, shares, means, variances)` returns the class with the largest $\ln \pi_k + \ln p(x \mid k)$ for each row, $(N,)$, with the share $\pi_k$ of the class.

### Example

Two columns, 200 rows of each class. The second class scatters four times as far. The nearest center is no better than a coin.

```python
rng = np.random.default_rng(0)
y = np.repeat([0, 1], 200)
X = rng.normal(size=(400, 2)) * np.where(y == 1, 4.0, 1.0)[:, None]
shares, means, variances = gaussian_nb_fit(X, y)
print(means.round(2), variances.round(2), sep="\n")
nearest = ((X[:, None] - means) ** 2).sum(axis=2).argmin(axis=1)
answers = gaussian_nb_predict(X, shares, means, variances)
print((nearest == y).mean(), (answers == y).mean())
print(gaussian_log_likelihood(np.zeros(2), np.zeros(2), np.ones(2)))
```

```text output
[[-0.1   0.02]
 [-0.18  0.05]]
[[ 0.96  1.01]
 [16.8  15.52]]
0.525 0.8975
-1.8378770664093453
```

### Rules

- The variance divides by the number of rows of the class, as `np.var` does.
- A column can be constant within a class, and its variance is 0 then. To avoid a division by 0, add $10^{-9}$ times the largest variance that any column has over *all* rows to every variance.
- Among classes that are equally likely, the smallest number wins.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: the term that people forget</summary>

$-\frac{1}{2} \ln(2 \pi v)$ is not the same for all classes here. What happens in the example at the point $(0, 0)$ if it is left out?

</details>

<details>
<summary>Hint 2: all rows and classes at once</summary>

`X[:, None] - means` has the shape $(N, K, D)$. Add up over the last axis, and one score for each row and class is left. A loop over rows and classes with the first function is fine, too.

</details>

## Theory

### The border is a curve

For one column with the mean 0 and the variances $v_0 < v_1$, the difference of the two scores is

$$\frac{1}{2} \ln \frac{v_1}{v_0} - \frac{x^2}{2} \left( \frac{1}{v_0} - \frac{1}{v_1} \right)$$

plus the logarithm of the ratio of the shares. It is positive near 0 and negative far away. So class 0 owns an interval, and in several dimensions an ellipse. If all classes had the *same* variances, the squares would cancel, and the borders would be straight lines, as in [LDA](classification-lda).

### Where the naive part hurts

The model knows only how wide each column is, and not whether two columns move together. Two classes that are slanted in opposite directions have the same means and the same variances. For this classifier they are identical.

## Explanation

The leading term $-\frac{1}{2} \ln v$ is the price for being wide. A class that scatters a lot explains every point a little, and none well. Without this term, the widest class would win everywhere, because its distances are always the smallest in units of its spread.

The tiny addition to the variances is what `GaussianNB` in scikit-learn does, with `var_smoothing=1e-9`. It scales with the data, so it works for millimeters and for kilometers. If a column is constant in one class, the class then rejects every row with another value, and nearly without appeal. That may be right or an accident of few rows. A larger addition is milder.

`gaussian_log_likelihood` returns logarithms because the density of 500 columns is not a number that a float can hold. It is used again for [mixtures of normal distributions](problem-98-gmm-responsibility), where nobody says to which class a row belongs.

## Afterwards

<details>
<summary>How can two classes with the same mean be told apart?</summary>

By their spread. Near the center the narrow class is more likely, and far away the wide one.

</details>

<details>
<summary>What happens if the term with the logarithm of the variance is left out?</summary>

The widest class wins everywhere, since in units of its large spread every point is close.

</details>

<details>
<summary>What can Gaussian naive Bayes not see?</summary>

Whether two columns move together. It knows a mean and a variance for each column alone.

</details>
