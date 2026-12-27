---
name: eval-corrected-resampled-t
title: Ten splits are not ten experiments
tags: [statistics, evaluation, cross-validation]
difficulty: Intermediate
---

## Statement

To compare two models, you divide the data ten times into training and test rows, train both each time, and note the difference of their scores: $d_1, \dots, d_k$. The mean of the differences is above 0. Is that luck?

The ordinary t-test divides the mean by its uncertainty, $\sqrt{s^2 / k}$, where $s^2$ is the variance of the differences. This would be right for ten *independent* experiments. But the ten training sets are mostly the same rows, so the differences resemble each other, and their variance is smaller than it should be. The test then finds differences that do not exist.

Nadeau and Bengio proposed a simple correction in 2003. The larger the test part is, compared to the training part, the more rows two splits have in common there, and the more is added:

$$t = \frac{\bar{d}}{\sqrt{\left(\frac{1}{k} + \frac{n_\text{test}}{n_\text{train}}\right) s^2}}$$

Write `corrected_resampled_t(diffs, n_train, n_test)`. `diffs` is $(k,)$, and the two numbers say how many rows each split has for training and for testing. Return a `float`.

### Example

Ten splits of 90 to 10. The mean difference is 1.2 points. The ordinary test gives 2.57, above the limit of 2.26 for ten values, and calls it real. With the correction, 1.77 is left.

```python
diffs = np.array([1, 3, -1, 2, 0, 2, 1, 3, -1, 2]) / 100
print(round(diffs.mean() / np.sqrt(diffs.var(ddof=1) / 10), 2))
print(round(corrected_resampled_t(diffs, n_train=90, n_test=10), 2))
```

```text output
2.57
1.77
```

### Rules

- $s^2$ divides by $k - 1$.
- Raise a `ValueError` if there are fewer than two differences, if all of them are equal, or if one of the two numbers of rows is not above 0.
- `diffs` is not changed.

### Hints

<details>
<summary>Hint 1: which variance</summary>

`np.var` divides by $k$ if you say nothing else. Which argument changes this?

</details>

<details>
<summary>Hint 2: only the ratio counts</summary>

90 and 10 give the same as 900 and 100. In which direction does the result move if the test part grows?

</details>

## Theory

### What goes wrong without the correction

The variance of a mean of $k$ independent values is $\sigma^2 / k$. If any two of the values have the correlation $\rho$, it is

$$\left( \frac{1}{k} + \frac{k - 1}{k} \rho \right) \sigma^2$$

The second part does not vanish, however many splits you make. And there is a second mistake: with a correlation, the measured $s^2$ is on average only $(1 - \rho) \sigma^2$. Put both together, and the factor is $\frac{1}{k} + \frac{\rho}{1 - \rho}$. The correction assumes $\rho = \frac{n_\text{test}}{n_\text{train} + n_\text{test}}$, and then $\frac{\rho}{1 - \rho} = \frac{n_\text{test}}{n_\text{train}}$.

### More splits do not help

With a thousand splits, the first part of the bracket is gone and the second is still there. The ordinary test, in contrast, becomes surer with each split, although not a single new row has come in. With enough splits it calls any difference real.

## Explanation

The function asks whether all values are equal *before* it divides. With `diffs.var() == 0` this can fail: the variance of ten times 0.1 is not always exactly 0 for a computer.

To decide, compare the result with the t-distribution with $k - 1$ degrees of freedom: `2 * scipy.stats.t.sf(abs(t), k - 1)` is the probability of a result at least as large if there is no difference.

The assumption about $\rho$ is a guess, and nobody can measure it exactly from one set of data. The correction makes the test careful and not perfect. If you have enough rows, one large test set and [McNemar's test](evaluation-mcnemar-test) avoid the question.

The same mistake is made with the random seeds of a neural network. Five seeds on the same split say how much the *seed* matters. They say nothing about other data.

## Afterwards

<details>
<summary>Why can the results of ten random splits of the same data not go into an ordinary t-test?</summary>

The training sets share most of their rows, so the results are not independent. The test thinks it knows more than it does, and finds differences that are none.

</details>

<details>
<summary>What does it bring to repeat the splitting a hundred times in place of ten?</summary>

The mean becomes steadier, but the uncertainty that comes from having only these rows stays. No new data have come in.

</details>
