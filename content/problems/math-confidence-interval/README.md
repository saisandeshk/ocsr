---
name: math-confidence-interval
title: An interval from five measurements
tags: [statistics, estimation]
difficulty: Beginner
---

## Statement

You train a model with five seeds and get the accuracies 0.81, 0.84, 0.79, 0.83 and 0.83. The mean is 0.82. With five other seeds, it would have been another number. A *confidence interval* says how far off the mean may be:

$$\bar x \pm c \cdot \frac{s}{\sqrt n}$$

Here $s$ is the standard deviation of the values (with $n - 1$ below the line), $s/\sqrt n$ is the standard error of the mean, and $c$ says how many standard errors it takes to be right in 95 % of all cases. With many values, $c$ is the well-known 1.96. With five, it has to be 2.78, because $s$ itself is only a rough guess then.

Write `mean_interval(values, confidence=0.95)`, which returns `(low, high)` for an array of $n$ values.

### Example

```python
runs = np.array([0.81, 0.84, 0.79, 0.83, 0.83])
print(np.round(mean_interval(runs), 3), np.round(mean_interval(runs, 0.5), 3))
print(np.round(mean_interval(np.tile(runs, 20)), 3))
```

```text output
[0.795 0.845] [0.813 0.827]
[0.816 0.824]
```

A hundred values with the same scatter pin the mean down six times as closely.

### Rules

- `t_reach(confidence, df)` in the starter gives $c$. The *degrees of freedom* are $n - 1$.
- With fewer than two values, nothing can be said about the scatter: raise a `ValueError`.

### Hints

<details>
<summary>Hint 1: the scatter of the values and that of the mean</summary>

`values.std(ddof=1)` says how far a single value lies from the mean. What has to be done to it to get the scatter of the mean itself?

</details>

<details>
<summary>Hint 2: two numbers out of three</summary>

The middle and the reach are all that you need. The interval is the middle minus and plus the reach.

</details>

## Theory

### Why the root of n

The variance of a sum of $n$ independent values is $n\sigma^2$, so the variance of their mean is $n\sigma^2/n^2 = \sigma^2/n$, and its standard deviation $\sigma/\sqrt n$. Four times as many runs halve the uncertainty.

### Why 1.96 is too little for five values

The number 1.96 assumes that $\sigma$ is known. But $s$ comes from the same five values. When they lie close together by accident, $s$ is too small, and so is the interval, at the very moment when it is wrong. With 1.96, an interval from five values holds the truth in only 88 % of all cases and not in 95 %. The t distribution corrects this. Its $c$ is 12.7 for two values, 2.78 for five, 2.09 for twenty and 1.96 in the end.

## Explanation

What does "95 %" promise? If everybody computed such an interval from data of their own, 95 % of these intervals would hold the true mean. The one that you have either holds it or not. It is a statement about the procedure.

The formula assumes that the values are independent and roughly normal. The accuracies of the five folds of a cross-validation are not independent, since their training sets overlap. [That needs a correction](eval-corrected-resampled-t).

For numbers that are not a mean, such as an F1 score or a median, there is no such formula. There one takes the [bootstrap](math-bootstrap-confidence-intervals).

## Afterwards

<details>
<summary>What is the difference between the standard deviation and the standard error?</summary>

The standard deviation says how far single values scatter. The standard error says how far the mean scatters if one repeats the whole thing. It is the first divided by $\sqrt n$.

</details>

<details>
<summary>Why is an interval from five values wider than ± 1.96 standard errors?</summary>

Because the scatter itself is estimated from five values, and is sometimes much too small. The t distribution makes up for that: with five values, the factor is 2.78.

</details>
