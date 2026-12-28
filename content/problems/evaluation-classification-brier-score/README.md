---
name: evaluation-classification-brier-score
title: A score that rewards honesty (Brier)
tags: [machine-learning, evaluation, probability]
difficulty: Beginner
---

## Statement

A weather service says "70% rain". How do you grade it, when all you ever see is whether it rained? In 1950, Glenn Brier proposed to take the squared error, with 1 for rain and 0 for none:

$$\text{Brier score} = \frac{1}{N} \sum_{n=1}^{N} (p_n - y_n)^2$$

It is 0 for a forecaster who is always sure and always right, 1 for one who is always sure and always wrong, and 0.25 for one who always says 50%.

Write `brier_score(y_true, y_prob)`. `y_true` holds 0 and 1, `y_prob` the predicted probabilities of a 1. Return a `float`.

The function is a line of arithmetic. The reason to care about it is in the theory below: of the many ways to grade a forecast, only a few make honesty the best policy, and this is one of them.

### Example

It rains on 7 of 10 days. The forecaster who says so does best, better than the one who exaggerates.

```python
rain = np.array([1] * 7 + [0] * 3)
for p in (0.5, 0.7, 0.9, 1.0):
    print(p, round(brier_score(rain, np.full(10, p)), 3))
```

```text output
0.5 0.25
0.7 0.21
0.9 0.25
1.0 0.3
```

### Rules

- Raise a `ValueError` if the lengths differ, if there is no example at all, if a label is neither 0 nor 1, or if a probability lies outside of 0 to 1.
- Neither array is changed.

### Hints

<details>
<summary>Hint 1: a check for all values at once</summary>

`((p < 0) | (p > 1)).any()` is true if a single value lies outside. What does it say about `nan`? The opposite question, whether *all* lie inside, treats that better.

</details>

## Theory

### Why honesty pays

Say it rains with the probability $q$, and you announce $p$. On average the score is

$$q (1 - p)^2 + (1 - q) p^2$$

Its derivative by $p$ is $2(p - q)$, which is 0 at $p = q$. So whatever you believe, you get the best grade by saying exactly that. A grade with this property is called a *proper scoring rule*. The [cross-entropy](classification-bce-loss) is another one.

Now take the absolute error in place of the square: $q(1 - p) + (1 - q)p$. This is a straight line in $p$, and its lowest point lies at an end. For $q = 0.7$ the best grade goes to $p = 1$. Whoever is graded this way learns to say "certain" every time. The square makes the whole difference.

### What is in the score

The score mixes two things. One is whether the probabilities are right: of all days with "70%", does it rain on 70%? The other is whether the forecasts say anything: always announcing the yearly mean is honest and useless. A low score needs both. To see them apart, look at the [calibration](evaluation-calibration).

## Explanation

In contrast to the cross-entropy, one mistake costs at most 1, even if the forecaster was completely sure. This makes the Brier score calmer: one absurd prediction cannot ruin the mean. Where a false certainty is dangerous, the cross-entropy is the better grade for the same reason.

The checks are there because a wrong input also gives a number. Scores in place of probabilities, or labels of $-1$ and 1, lead to results that look like a poor model.

To know whether a score is good, compare it with that of the constant forecast. If it rains on 10% of the days, always saying 10% gives $0.1 \cdot 0.9 = 0.09$. This is a good score for no work at all.

## Afterwards

<details>
<summary>What does it mean that a grade for forecasts is proper?</summary>

You get the best expected grade by announcing the probability that you really believe in. Exaggerating and hedging both cost.

</details>

<details>
<summary>Why is the absolute error a bad grade for probabilities?</summary>

It is a straight line in the announced probability, so its best value lies at 0 or 1. It teaches the forecaster to say "certain" whenever something is more likely than not.

</details>

<details>
<summary>An event happens in 10% of all cases. Which Brier score do you get for always saying 10%?</summary>

$0.1 \cdot 0.9 = 0.09$. A model has to do better than this to be of any use.

</details>
