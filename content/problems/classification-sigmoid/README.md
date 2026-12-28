---
name: classification-sigmoid
title: From a score to a probability
tags: [machine-learning, logistic-regression, numerics]
difficulty: Beginner
---

## Statement

A linear model returns any number, from very negative to very large. To answer "will this loan be paid back?" you want a probability, a number between 0 and 1. The *sigmoid* squeezes the one into the other:

$$\sigma(z) = \frac{1}{1 + e^{-z}}$$

A score of 0 becomes one half, large scores come near 1, and very negative ones near 0.

Write `sigmoid(z)`. `z` is an array of any shape, and the result has the same shape.

The formula is short, and as it stands it fails. For $z = -1000$, $e^{-z}$ is too large for a float: the computer warns and goes on with infinity. Your function has to be right for every score, and also exact for those far below 0, where the probability is tiny but not 0.

### Example

```python
print(sigmoid(np.array([-2.0, 0.0, 2.0])).round(3))
print(sigmoid(np.array([-1000.0, -700.0, 1000.0])))
```

```text output
[0.119 0.5   0.881]
[0.00000000e+000 9.85967654e-305 1.00000000e+000]
```

### Rules

- No score leads to an overflow or to a `nan`. It is fine if a number becomes so small that it turns into 0.
- For very negative scores the first digits are right: $\sigma(-700)$ is $9.86 \cdot 10^{-305}$, not 0 and not some other tiny number.
- `z` can hold whole numbers. It is not changed.

### Hints

<details>
<summary>Hint 1: a second form</summary>

Multiply the numerator and the denominator of the fraction by $e^z$. For which scores is this new form harmless, and for which the old one?

</details>

<details>
<summary>Hint 2: two forms in one array</summary>

`np.where(z >= 0, a, b)` computes both `a` and `b` for all numbers and chooses afterwards, so the overflow still happens. Make the exponent harmless first: what is $-\lvert z \rvert$ at most?

</details>

<details>
<summary>Hint 3: a common piece</summary>

Let $t = e^{-\lvert z \rvert}$, which lies between 0 and 1 for every score. One form is then $\frac{1}{1 + t}$ and the other $\frac{t}{1 + t}$.

</details>

## Theory

### Where the formula comes from

A probability $p$ can also be given as *odds*, $\frac{p}{1-p}$: 0.8 is 4 to 1. Odds run from 0 to infinity. Their logarithm runs from minus to plus infinity, like the output of a linear model. So let the model predict the logarithm of the odds:

$$\ln \frac{p}{1 - p} = z$$

Solved for $p$, this is the sigmoid. It also says what a weight means: if a feature grows by 1, its weight is added to $z$, and the odds are multiplied by $e^{w}$.

### Two properties worth knowing

$\sigma(-z) = 1 - \sigma(z)$: the curve is the same from both sides. And its slope is $\sigma(z)(1 - \sigma(z))$, at most $\frac{1}{4}$, in the middle. Far out it is nearly flat, so a model that is sure and wrong would learn slowly if one looked at the slope of the sigmoid alone.

## Explanation

Both forms are the same number. $\frac{1}{1+e^{-z}}$ is safe for $z \ge 0$, and $\frac{e^z}{1+e^z}$ for $z < 0$. In each, the exponential is at most 1.

A common way out is to cut the scores off, `np.clip(z, -500, 500)`. It prevents the overflow, but then everything below $-500$ gets the same probability. For a single prediction this does not matter. In a sum of logarithms it does.

For many uses you should not compute the probability at all. The loss needs its logarithm, and there are formulas that get from the score to the logarithm without the detour. `torch.nn.BCEWithLogitsLoss` takes the scores for this reason. `scipy.special.expit` is a ready-made sigmoid that is exact everywhere.

## Afterwards

<details>
<summary>What does the score of a logistic model mean, before the sigmoid?</summary>

The logarithm of the odds, $\ln \frac{p}{1-p}$. A score of 0 stands for even odds.

</details>

<details>
<summary>Why does the formula $1 / (1 + e^{-z})$ fail for very negative scores, and what helps?</summary>

$e^{-z}$ becomes too large for a float. For negative scores one uses the same fraction in the form $e^z / (1 + e^z)$, in which the exponential stays below 1.

</details>

<details>
<summary>A feature has the weight 0.7 in a logistic model. What happens to the odds if it grows by 1?</summary>

They are multiplied by $e^{0.7}$, which is about 2.

</details>
