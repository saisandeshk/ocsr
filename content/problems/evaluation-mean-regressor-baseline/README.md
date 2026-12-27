---
name: evaluation-mean-regressor-baseline
title: The best single number
tags: [machine-learning, evaluation, baselines, statistics]
difficulty: Beginner
---

## Statement

You have to predict how many minutes the bus will be late, and all you have is a list of past delays. You may say one number, the same every day. Which one? It depends on how you are judged.

- If the *squared* errors count, the best number is the mean.
- If the *absolute* errors count, it is the median.
- If being too low is worse than being too high, it is a number further up. The *pinball loss* describes this: each minute too low costs $q$, each minute too high costs $1 - q$, with a $q$ between 0 and 1. The best number is then the $q$-quantile: the value below which the share $q$ of all delays lies.

Write `best_constant(y, loss, q=0.5)`. `loss` is `"squared"`, `"absolute"` or `"pinball"`. Return the number as a `float`. Then write `constant_error(y_train, y_test, loss, q=0.5)`, which takes the best number for the training delays and returns its mean loss on the test delays.

### Example

One day the bus was two hours late. The mean follows it, the median does not.

```python
delays = np.array([0.0, 1, 2, 2, 3, 4, 120])
for loss in ("squared", "absolute", "pinball"):
    print(loss, round(best_constant(delays, loss, q=0.9), 2))
print(constant_error(delays, np.array([1.0, 2.0, 9.0]), "absolute"))
```

```text output
squared 18.86
absolute 2.0
pinball 50.4
2.6666666666666665
```

### Rules

- For the median and the quantile, take those of `np.median` and `np.quantile`.
- The losses for one example with the target $y$ and the prediction $c$ are $(y - c)^2$, $\lvert y - c \rvert$, and for the pinball loss $q (y - c)$ if $y > c$, otherwise $(1 - q)(c - y)$.
- An unknown `loss` raises a `ValueError`, in both functions.

### Hints

<details>
<summary>Hint 1: the pinball loss in one line</summary>

With $d = y - c$, the two cases are $q\,d$ for a positive $d$ and $(q - 1)\,d$ for a negative one. Which of the two is the larger number in each case?

</details>

<details>
<summary>Hint 2: train and test</summary>

The number is learned from one set, and the error is measured on the other. The second function can call the first.

</details>

## Theory

### Why the mean, and why the median

The squared error $\sum (y_n - c)^2$ has the derivative $-2 \sum (y_n - c)$, which is 0 at the mean. There, the *distances* above and below are in balance, so one far value has to be made up for by many near ones.

The absolute error grows by 1 for each value below $c$ when $c$ moves up by one, and falls by 1 for each value above it. It is in balance when as many values lie above as below: at the median. How far away they are plays no role.

For the pinball loss, a value above weighs $q$ and one below $1 - q$. The balance is at $q \cdot N_\text{above} = (1 - q) \cdot N_\text{below}$, which holds where the share $q$ lies below.

### What this says about models

A model trained with the squared error predicts the *mean* of what can happen for an input, and one trained with the absolute error the *median*. With the pinball loss it predicts a quantile. Two such models, for $q = 0.05$ and $q = 0.95$, give an interval: "between 1 and 9 minutes, in nine of ten cases". For stock in a shop or beds in a hospital, that is worth more than the best single guess.

## Explanation

`np.maximum(q * d, (q - 1) * d)` is the pinball loss without a case. For $q = \frac{1}{2}$ it is half the absolute error.

The error on the test set is what a model has to beat. It is also the denominator in [$R^2$](evaluation-regression-r2-score), up to the detail that there the mean of the *test* values is taken.

For data with an order in time, there is a better opponent than any constant: the last value, or the value of a week ago. Many models for shares and for the weather do not beat it.

## Afterwards

<details>
<summary>Which single number is best if the squared errors count, and which for the absolute ones?</summary>

The mean, and the median.

</details>

<details>
<summary>What does a model learn to predict if you train it with the absolute error in place of the squared one?</summary>

The median of what can happen for an input, in place of the mean. Outliers then have little influence.

</details>

<details>
<summary>How do you get a model that says "in 95% of all cases it takes less than this"?</summary>

Train it with the pinball loss and $q = 0.95$. Its best prediction is the quantile.

</details>
