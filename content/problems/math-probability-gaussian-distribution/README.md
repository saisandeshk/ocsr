---
name: math-probability-gaussian-distribution
title: How high must a door be?
tags: [math, probability, normal-distribution]
difficulty: Intermediate
---

## Statement

Heights of people, errors of measurement, sums of many small effects: they follow the *normal distribution*, the bell curve. Its formula gives no probability. The height of the curve is a *density*, and a probability is the *area* under it between two limits:

$$P(a \le X \le b) = \frac{1}{\sigma \sqrt{2\pi}} \int_a^b e^{-(x - \mu)^2 / (2\sigma^2)}\, dx$$

This integral has no formula in ordinary functions, so it got a name of its own. For the standard curve with $\mu = 0$ and $\sigma = 1$, the area to the *right* of $z$ is $\frac{1}{2}\, \text{erfc}(z / \sqrt{2})$, and Python has `math.erfc`.

Write two functions.

`share_between(low, high, mean, sd)` returns the probability of a value between `low` and `high`, as a `float`.

`exceeded_by(share, mean, sd)` answers the reverse question: which value do only this share of all values exceed?

### Example

Let heights have a mean of 176 cm and a standard deviation of 7. Nearly 16% are taller than 183. For a door at which one person in a thousand has to bend, it takes 197.6 cm. And an event beyond ten standard deviations is not impossible, only very rare.

```python
from math import inf

print(round(share_between(183, inf, 176, 7), 4))
print(round(share_between(169, 183, 176, 7), 4))
print(round(exceeded_by(0.001, 176, 7), 1))
print(share_between(10, inf, 0, 1))
```

```text output
0.1587
0.6827
197.6
7.619853024160595e-24
```

### Rules

- `low` may be `-math.inf` and `high` may be `math.inf`, and `low <= high`. `sd` is above 0.
- `math.erf` and `math.erfc` are allowed, and nothing from `scipy` or `statistics`.
- Areas far out are tiny and still have to be right: the tests allow a relative error of `1e-8`, on both sides, up to 30 standard deviations.
- `share` lies between `1e-9` and `1 - 1e-9`. The tests allow an error of `1e-6` standard deviations.

### Hints

<details>
<summary>Hint 1: one curve for all</summary>

How many standard deviations does a limit lie from the mean? With this number, every normal distribution becomes the standard one.

</details>

<details>
<summary>Hint 2: a difference of two nearly equal numbers</summary>

The area between 10 and 11 is a difference of two areas. Which two: those to the left of the limits, both 0.99999…, or those to the right, both tiny? What do you do with limits that lie on the left side? The curve is symmetric.

</details>

<details>
<summary>Hint 3: the reverse</summary>

The share above a value falls as the value grows. Between which two values do you search, and how do you halve the interval?

</details>

## Theory

### Counting in standard deviations

Substitute $z = (x - \mu) / \sigma$ in the integral. Then $dx = \sigma\, dz$, the $\sigma$ in front cancels, and what is left is the standard curve between $\frac{a - \mu}{\sigma}$ and $\frac{b - \mu}{\sigma}$. So one table is enough for all normal distributions: 68.3% lie within one standard deviation, 95.4% within two, 99.7% within three.

### Where the digits go

A float has about 16 digits. The area to the left of $z = 10$ is $1 - 7.6 \cdot 10^{-24}$, and the closest float to it is 1. So $1 - 1 = 0$, and the answer is lost. The area to the right of 10, computed directly, has all its digits. That is the only reason why there is an `erfc` beside `erf`, though $\text{erfc}(x) = 1 - \text{erf}(x)$ on paper.

## Explanation

The density at a point can be larger than 1. With $\sigma = 0.1$, the top of the curve is at 3.99. Only areas are probabilities, and the probability of exactly 180.000… cm is 0.

`exceeded_by` has no formula either. Halving an interval works for every function that only falls, and 60 halvings are enough for all digits. SciPy has `norm.sf` and `norm.isf` for the two functions. The "sf" stands for the *survival function*, the area to the right.

Take care with the far ends in practice. With one value per second since the beginning of the universe, the normal curve would not expect a single one beyond 10 standard deviations. Stock markets have seen a day of 20. The middle of real data often looks normal, and the ends do not.

## Afterwards

<details>
<summary>The density of a normal distribution is 3.99 at some point. Is this an error?</summary>

No. A density is no probability and may be larger than 1. The area under the whole curve is 1.

</details>

<details>
<summary>How do you turn any normal distribution into the standard one?</summary>

Subtract the mean and divide by the standard deviation.

</details>

<details>
<summary>Why is $1 - P(X \le 10)$ a bad way to compute a small area?</summary>

$P(X \le 10)$ is rounded to 1, so the result is 0. Compute the area to the right directly.

</details>
