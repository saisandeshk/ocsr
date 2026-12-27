---
name: problem-38-sample-size-for-proportion
title: How many visitors does it take?
tags: [statistics, experiments]
difficulty: Intermediate
---

## Statement

The shop sells to 10 % of its visitors, and a new page might lift this to 11 %. If the test runs with too few visitors, the lift will drown in the noise, and a good page will be thrown away. How many are needed is computed before the test begins, from three numbers that you choose:

- the lift that you do not want to miss: from $p_0$ to $p_1$,
- $\alpha$, how often you accept to see an effect where there is none,
- the *power*, how often you want to find the effect if it is there.

With $z_q$, the point of the normal curve that has the share $q$ on its left, each group needs

$$n = \frac{(z_{1 - \alpha/2} + z_{\text{power}})^2 \, \big(p_0(1-p_0) + p_1(1-p_1)\big)}{(p_1 - p_0)^2}$$

visitors, rounded up. Write

- `visitors_needed(p0, p1, alpha=0.05, power=0.8)`: the number for *each* group, an `int`.
- `power_of(n, p0, p1, alpha=0.05)`: the other way round, the power that a test with `n` visitors in each group has.

### Example

Half of the lift costs four times the visitors. And a test with 3,000 visitors in each group finds the lift in one case of four.

```python
print(visitors_needed(0.10, 0.11), visitors_needed(0.10, 0.105))
print(visitors_needed(0.10, 0.11, power=0.9))
print(round(power_of(3000, 0.10, 0.11), 3), round(power_of(14749, 0.10, 0.11), 3))
```

```text output
14749 57760
19744
0.243 0.8
```

### Rules

- `NORMAL.inv_cdf(q)` in the starter gives $z_q$, and `NORMAL.cdf(z)` goes the other way.
- `p1` may be smaller than `p0`: then you look for a loss. Equal rates are refused with a `ValueError`.
- `power_of` leaves out the tiny chance of finding an effect with the wrong sign.

### Hints

<details>
<summary>Hint 1: from n to the power</summary>

Solve the formula for $z_{\text{power}}$. The standard error of the difference, $\sqrt{(p_0(1-p_0) + p_1(1-p_1))/n}$, comes out along the way.

</details>

<details>
<summary>Hint 2: the sign of the lift</summary>

In the first formula, the lift is squared. In the second one, it is not. What does its sign do there?

</details>

## Theory

### Two curves

Without an effect, the measured difference scatters around 0 with the standard error $\text{se}$. The test sounds the alarm beyond $z_{1-\alpha/2} \cdot \text{se}$, which is 1.96 for 5 %. With an effect $\delta$, the difference scatters around $\delta$. To land beyond the limit in 80 % of all cases, $\delta$ has to lie another $0.84\,\text{se}$ further out:

$$\delta = (z_{1-\alpha/2} + z_{\text{power}}) \cdot \text{se} = 2.80 \cdot \text{se}$$

Put $\text{se}^2 = \big(p_0(1-p_0) + p_1(1-p_1)\big)/n$ into this, solve for $n$, and the formula above is there.

### What makes it expensive

The lift stands squared below the line. Half the lift needs four times as many visitors, a tenth of it a hundred times. Everything else (90 % instead of 80 % power, 1 % instead of 5 % for $\alpha$) costs a third or a half more. So the first question is always: which lift would still be worth the work?

## Explanation

The solution computes the sum of the variances once in each function. `power_of` uses `abs(p1 - p0)`, since a loss of one point is found as often as a gain of one point, up to the small change of the variance.

A test with 24 % power is not only likely to fail. When it does find something, the measured lift must have been far above the truth to get beyond the limit. In the example, a lift counts only from about 1.55 points on, although the truth is 1. Small tests that succeed exaggerate.

After the test, the power says nothing new. "It was not significant, but the power was low" is what the interval of the difference shows already, and better.

## Afterwards

<details>
<summary>You want to find an effect that is half as large. How many more visitors does it take?</summary>

Four times as many. The effect stands squared in the denominator.

</details>

<details>
<summary>What does "80 % power" mean?</summary>

If the effect has the size that was planned for, 80 % of such tests find it. One in five misses it.

</details>
