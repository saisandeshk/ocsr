---
name: evaluation-classification-log-loss
title: What a confident mistake costs (log loss)
tags: [evaluation, probability]
difficulty: Beginner
---

## Statement

A model says "95 %", and not only "yes". A good score for it has to look at both: was it right, and how sure was it? *Log loss* asks one thing for each example: which probability did the model give to what really happened? The answer is counted as its negative logarithm, and all examples are averaged:

$$\ell = -\frac1N \sum_{i} \ln q_i, \qquad q_i = \begin{cases} p_i & \text{if } y_i = 1 \\ 1 - p_i & \text{if } y_i = 0 \end{cases}$$

By itself, a log loss of 0.35 says little. If only one example in ten is positive, somebody who knows nothing but this share, and always says 10 %, gets 0.325 already. So write two functions:

- `log_loss(y, p, eps=1e-15)`, for the labels `y` (0 or 1) and the probabilities `p` of class 1, both with the shape $(N,)$.
- `skill(y, p)`, which is $1 - \ell / \ell_0$. Here $\ell_0$ is the loss of always saying the share of positives in `y`. A skill of 1 is perfect, 0 is no better than knowing the share, and below 0 is worse than that.

### Example

It rained on three of ten days. `honest` says 70 % before a rainy day and 20 % before a dry one. `bold` always says 99 % or 1 %, and is wrong a single time.

```python
rain = np.array([1, 0, 0, 1, 0, 0, 0, 1, 0, 0])
honest = np.where(rain == 1, 0.7, 0.2)
bold = np.where(rain == 1, 0.99, 0.01)
bold[7] = 0.01
print(round(log_loss(rain, honest), 3), round(log_loss(rain, bold), 3))
print(round(skill(rain, honest), 3), round(skill(rain, bold), 3))
```

```text output
0.263 0.47
0.569 0.231
```

The one confident mistake costs more than all ten honest forecasts together.

### Rules

- Before the logarithm, `p` is limited to the range from `eps` to `1 - eps`. A probability of 0 for something that happens costs 34.5 and not infinity.
- For `skill`, there are always both classes in `y`.
- `y` and `p` are not changed.

### Hints

<details>
<summary>Hint 1: the probability of what happened</summary>

`np.where` can pick `p` or `1 - p` for each example. After that, there is one formula for all.

</details>

<details>
<summary>Hint 2: the forecast that knows only the share</summary>

It is an array as long as `y` that holds the same number everywhere. Your first function can judge it.

</details>

## Theory

### Why the logarithm?

If the examples are independent, the probability that a model gives to *all* that happened is the product $q_1 q_2 \cdots q_N$. A better model makes the data more probable. The logarithm turns the product into a sum, and the minus sign turns "large is good" into a loss.

### Why honesty is the best strategy

Suppose that it rains with the true probability $r$, and the model says $p$. Its expected loss is

$$-r \ln p - (1 - r) \ln (1 - p)$$

The derivative by $p$ is $-\frac{r}{p} + \frac{1-r}{1-p}$, which is 0 only at $p = r$. Whoever says more or less than what they believe pays for it. Such a score is called *proper*. The share of right answers is not: there, saying 51 % and 99 % count the same.

## Explanation

The price of a mistake grows without a limit. "50 %" costs 0.69, "10 %" for what happened costs 2.3, "1 %" costs 4.6. A few very sure mistakes can outweigh thousands of good forecasts. If that is not what your task needs, look at the [Brier score](evaluation-classification-brier-score), where one example costs at most 1.

The limit `eps` only keeps the result finite. A model that says 0 or 1 claims to know. Better give it a reason to say 0.001.

Training a classifier with cross-entropy is minimizing exactly this number. `sklearn.metrics.log_loss` computes the same.

## Afterwards

<details>
<summary>What does log loss look at in each example?</summary>

The probability that the model gave to what really happened. It is counted as its negative logarithm.

</details>

<details>
<summary>A model has a log loss of 0.3. Why does this say little by itself?</summary>

It depends on how rare the classes are. Compare it with a forecast that always says the share of positives. With 1 positive in 10, that one gets 0.325 without looking at anything.

</details>
