---
name: evaluation-regression-r2-score
title: Better than the mean? (R squared)
tags: [machine-learning, evaluation, regression]
difficulty: Beginner
---

## Statement

A model that predicts prices is off by 12,000 on average. Is that good? For flats it may be, for bicycles it is not. $R^2$ compares the errors with those of the simplest competitor there is, one that always says the mean:

$$R^2 = 1 - \frac{\sum_n (y_n - \hat{y}_n)^2}{\sum_n (y_n - \bar{y})^2}$$

It is 1 if every prediction is right, 0 if the model is no better than the mean, and below 0 if it is worse.

Write `r2_score(y_true, y_pred)`. Both have the shape $(N,)$, and $\bar{y}$ is the mean of `y_true`. Return a `float`.

### Example

Three models for the same four prices: a good one, the mean, and one that has the order upside down.

```python
y = np.array([1.0, 2.0, 3.0, 4.0])
for predicted in ([1.1, 1.9, 3.2, 3.8], [2.5, 2.5, 2.5, 2.5], [4.0, 3.0, 2.0, 1.0]):
    print(r2_score(y, np.array(predicted)))
```

```text output
0.98
0.0
-3.0
```

### Rules

- If all targets are equal, there is nothing to be explained. Raise a `ValueError`. This holds for three times 0.1 as well, whose mean is not exactly 0.1 for a computer.
- Raise a `ValueError` if the shapes differ, even if NumPy could subtract the arrays.
- Neither array is changed.

### Hints

<details>
<summary>Hint 1: which one is the truth?</summary>

The two arguments do not play the same part. The mean in the denominator is that of the targets. What would come out if you swapped them in the third model of the example?

</details>

## Theory

### What the number says

The denominator measures how much the targets vary, and the numerator how much of this is left as error. So $R^2$ is often called the share of the variance that the model explains. This is a good picture for values between 0 and 1. Below 0 there is no share any more, only a model that harms.

On its own training data, linear regression with a bias can never fall below 0: with all weights at 0 it would be the mean already. On new data nothing prevents it. A negative $R^2$ on test data is a clear sign that a model has learned something that is not so.

### What it does not say

$R^2$ depends on how much the targets vary in the data at hand. The same model, with the same errors, gets a high value on flats from 20 to 400 square meters and a low one on flats from 60 to 70. So the values from two different sets of data cannot be compared. If you want to know how far off a prediction will be, use the root of the mean squared error, which has the unit of the target.

## Explanation

It pays to be strict with the shapes. With $(N, 1)$ and $(N,)$, NumPy makes a table of all pairs, and the result is a negative number that looks like a poor model.

The test for equal targets asks for the values and not for a denominator of exactly 0: the mean of three times 0.1 is not exactly 0.1 for a computer, and a tiny denominator would give an enormous number.

`sklearn.metrics.r2_score` takes the truth first as well, and returns 0 or 1 for constant targets in place of an error.

## Afterwards

<details>
<summary>What does an $R^2$ of 0 mean, and what does a negative one?</summary>

At 0 the model is as good as always predicting the mean of the targets. Below 0 it is worse than that.

</details>

<details>
<summary>A model has an $R^2$ of 0.9 on one city and 0.5 on another. Is it worse there?</summary>

Not necessarily. If the prices vary less in the second city, the same errors give a lower value. Compare the errors themselves.

</details>
