---
name: evaluation-mcnemar-test
title: Is the new model really better? (McNemar)
tags: [statistics, evaluation, classification]
difficulty: Intermediate
---

## Statement

Two models have answered the same 100 questions. The old one was right on 85, the new one on 90. Is the new one better, or was it luck?

All questions that both got right say nothing about this, and neither do those that both got wrong. What counts are the questions on which only one of them was right. Let A be the new model and B the old one. $b$ is the number of questions on which only A was right, and $c$ that on which only B was. If both models were equally good, each of these would be a toss of a coin, and $b$ and $c$ would be about the same.

*McNemar's test* measures how far they are apart:

$$\frac{(\lvert b - c \rvert - 1)^2}{b + c}$$

Write `mcnemar_statistic(y_true, pred_a, pred_b)`, which returns this number as a `float`. All three have the shape $(N,)$. A value above 3.84 comes up in less than 5% of all cases if the two models are equally good.

### Example

Twice 90 right against 85. In the first case the models agree on nearly everything, and all five differences speak for A. In the second they disagree on 25 questions, 15 to 10. There, a lead of five is nothing. In the third the lead is large enough.

```python
def answers(only_a, only_b, both):
    truth = np.ones(100, dtype=int)
    a, b = np.zeros(100, dtype=int), np.zeros(100, dtype=int)
    a[: both + only_a] = 1
    b[:both] = 1
    b[both + only_a : both + only_a + only_b] = 1
    return truth, a, b

for only_a, only_b, both in ((5, 0, 85), (15, 10, 75), (25, 10, 60)):
    truth, a, b = answers(only_a, only_b, both)
    print(a.sum(), b.sum(), round(mcnemar_statistic(truth, a, b), 2))
```

```text output
90 85 3.2
90 85 0.64
85 70 5.6
```

### Rules

- If the models never differ, return 0.
- The 1 that is taken off must not turn a small difference into a large one: with $b = c$, the result is 0.
- There may be more than two classes. Only right or wrong counts.

### Hints

<details>
<summary>Hint 1: two masks</summary>

`pred_a == y_true` says for each question whether A was right. With such a mask for each model, how do you mark the questions on which only A was right?

</details>

<details>
<summary>Hint 2: the 1 that is taken off</summary>

For $b = c$, the bracket is $0 - 1$, and its square is 1. Which function keeps the bracket from falling below 0?

</details>

## Theory

### Why only the differences count

If both models are equally good, each of the $n = b + c$ differing questions falls to A or to B with probability $\frac{1}{2}$. Then $b$ has the mean $\frac{n}{2}$ and the variance $\frac{n}{4}$. So

$$\left( \frac{b - n/2}{\sqrt{n/4}} \right)^2 = \frac{(b - c)^2}{b + c}$$

is the square of a number that is nearly normally distributed, with the mean 0 and the variance 1. Such a square lies above $1.96^2 = 3.84$ in 5% of all cases.

The counts are whole numbers and the normal distribution is smooth. Taking 1 off the difference makes up for this. It is the *continuity correction*, and it makes the test a little more careful.

### Why not compare the two percentages

90% and 85% look like two separate measurements, each with its own error. But the questions were the same. If a question is hard, it is hard for both, and this part of the luck cancels out in the comparison. A test that ignores the pairing sees 90 of 100 against 85 of 100 and finds nothing, in the first case of the example too.

## Explanation

`only_a = right_a & ~right_b` marks the first group. Comparing the two predictions with each other, `pred_a != pred_b`, is something else as soon as there are three classes: both can be wrong in different ways.

With few differences, about 25 or less, the approximation is rough. Then one takes the exact probability that a coin falls this way or more unevenly: `scipy.stats.binomtest(b, b + c)`. In the first case of the example it is $2 \cdot 0.5^5 = 0.0625$, so five to nothing is not enough.

A large value says that the difference is probably not luck. It does not say that it is large or that it matters. With a million questions, a difference of a tenth of a percent is certain and may still be worth nothing.

## Afterwards

<details>
<summary>Two models were tested on the same cases. Which cases tell which one is better?</summary>

Those on which exactly one of them is right. The cases that both get right or both get wrong say nothing.

</details>

<details>
<summary>Why is it better to test two models on the same cases than each on its own?</summary>

A hard case is hard for both, so this part of the chance cancels out, and smaller differences can be seen.

</details>
