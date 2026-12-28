---
name: math-ab-testing
title: Is the new button really better?
tags: [statistics, experiments]
difficulty: Intermediate
---

## Statement

2,000 visitors saw the old button, and 180 of them bought something. 2,000 others saw the new one, and 220 bought: 9 % against 11 %. Is the new button better, or was it luck? A test turns this into a number: if both buttons were equally good, how probable would a difference of this size, or a larger one, be?

Write `two_proportion_test(sold_a, seen_a, sold_b, seen_b)`. It returns three things:

- the difference $\hat p_B - \hat p_A$,
- the *p-value* of the test, where both buttons are assumed to be equally good,
- the 95 % interval for the difference, a pair `(low, high)`.

The two calculations use two different standard errors. For the test, both groups are one large group with the common rate $\bar p$, since that is what is being assumed. For the interval, each group has its own rate:

$$\text{se}_0 = \sqrt{\bar p (1 - \bar p) \left(\tfrac{1}{n_A} + \tfrac{1}{n_B}\right)}, \qquad \text{se} = \sqrt{\frac{\hat p_A (1 - \hat p_A)}{n_A} + \frac{\hat p_B (1 - \hat p_B)}{n_B}}$$

The p-value is the area of the normal curve beyond $\pm z$ with $z = (\hat p_B - \hat p_A)/\text{se}_0$, on both sides. The interval is the difference $\pm\, 1.96 \cdot \text{se}$.

### Example

```python
difference, p, (low, high) = two_proportion_test(180, 2000, 220, 2000)
print(f"{difference:.3f}, p = {p:.3f}, between {low:.4f} and {high:.4f}")
difference, p, (low, high) = two_proportion_test(18, 200, 22, 200)
print(f"{difference:.3f}, p = {p:.3f}, between {low:.4f} and {high:.4f}")
```

```text output
0.020, p = 0.035, between 0.0014 and 0.0386
0.020, p = 0.505, between -0.0388 and 0.0788
```

The same two rates with a tenth of the visitors say next to nothing.

### Rules

- `NORMAL.cdf(z)` in the starter gives the area of the normal curve to the left of `z`.
- For the factor, take `NORMAL.inv_cdf(0.975)`, which is 1.95996….
- If nobody bought anything, or everybody did, the difference is 0 and the p-value 1.

### Hints

<details>
<summary>Hint 1: both sides</summary>

A difference of −2 points would have surprised you as much as one of +2. So the area counts twice: left of $-|z|$ and right of $|z|$.

</details>

<details>
<summary>Hint 2: when is something divided by 0?</summary>

What is $\bar p (1 - \bar p)$ if nobody bought anything? Take care of this before you compute $z$.

</details>

## Theory

### Why the errors look like this

Whether one visitor buys is a coin toss with the probability $p$, and its variance is $p(1-p)$. The rate of $n$ visitors is a mean of $n$ tosses, so its variance is $p(1-p)/n$. The variances of two independent groups add up for their difference. The root of this sum is the standard error: how far the difference typically lies from the truth.

### What the p-value says, and what it does not

$p = 0.035$ means: if the two buttons were equally good, 3.5 % of all such experiments would show a difference at least this large. It does *not* mean that the new button is better with a probability of 96.5 %.

The interval says more. From 0.1 to 3.9 points, everything fits the data. If a button has to bring one point to be worth the work, the experiment has not decided the question, although it is "significant".

## Explanation

Why two standard errors? A test always asks "what if there were no difference?". Under this assumption, both groups share one rate, and the best guess for it comes from everybody together. The interval makes no such assumption. In practice, the two are nearly the same. They differ when the rates are small and the groups unequal.

The normal curve is an approximation. It is good if each group has at least about ten who bought and ten who did not. With fewer, one computes exactly (Fisher's test).

The whole calculation counts *visitors*. If one visitor appears ten times because the log has a row per page view, the ten rows are not independent, and the interval becomes too narrow.

## Afterwards

<details>
<summary>An experiment ends with p = 0.03. What does this number mean?</summary>

If there were no difference, 3 % of such experiments would show one at least this large. It is not the probability that there is no difference.

</details>

<details>
<summary>Why does an interval for the difference say more than the p-value?</summary>

It shows which sizes of the effect fit the data. A significant effect may be too small to matter, and one that is not significant may still be large.

</details>
