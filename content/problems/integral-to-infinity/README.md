---
name: integral-to-infinity
title: A finite area without an end, computed with 400 values (improper integrals)
tags: [integrals, numerics, change of variables]
difficulty: Advanced
---

## Statement

The region under $\frac{1}{x^2}$ from 1 on never ends, and its area is 1. The region under $\frac1x$ looks the same, and its area is infinite. For the first kind a program should give the number. But how, if there are infinitely many slices to add up? One moves the whole axis into a new variable, in which the function dies out so fast at both ends that a short, simple sum is right to 15 digits.

Write four functions.

- `tail(p)` returns the area under $x^{-p}$ from 1 to infinity, and `head(p)` the one from 0 to 1, as formulas. The result is `math.inf` if there is no finite area.
- `to_infinity(f)` returns $\displaystyle\int_0^\infty f(x)\,dx$. Substitute

$$x = \exp\left(\tfrac\pi2 \sinh t\right)$$

- `from_zero(f, b)` returns $\displaystyle\int_0^b f(x)\,dx$ for a function that may grow beyond all bounds at 0. Substitute

$$x = \frac{b}{1 + \exp(-\pi \sinh t)}$$

In both cases $t$ runs over all real numbers. Add up the values at $t = \dots, -2h, -h, 0, h, 2h, \dots$ and multiply by the step $h$. With $h = \frac{1}{32}$ and $|t| \le 6$, these are 385 values.

### Example

Areas that are known: $1$, $\frac\pi2$, and $\sqrt\pi$ for a function that has no end on either side. Then $\frac{1}{\sqrt x}$ and $\ln x$ from 0 to 1.

```python
import math
print(tail(2), tail(1), head(0.5), head(2))
print(to_infinity(lambda x: math.exp(-x)))
print(to_infinity(lambda x: 1 / (1 + x * x)), math.pi / 2)
print(to_infinity(lambda x: math.exp(-x) / math.sqrt(x)), math.sqrt(math.pi))
print(from_zero(lambda x: 1 / math.sqrt(x), 1), from_zero(math.log, 1))
```

```text output
1.0 inf 2.0 inf
1.0
1.5707963267948963 1.5707963267948966
1.7724538509055157 1.7724538509055159
2.0000000000000004 -0.9999999999999998
```

### Rules

- `p` is a number larger than 0, `b` is larger than 0.
- `f` is called at most 1000 times for one integral, and never at 0. It is smooth for $x > 0$.
- For large $x$, `f` falls at least as fast as $x^{-3/2}$. Near 0 it grows at most as fast as $x^{-3/4}$. In the tests, `f` can be called with every float larger than 0 without an error.
- Results are compared with a relative error of $10^{-10}$.
- `math` is allowed, and no integration from a library.

### Hints

<details>
<summary>Hint 1: the factor that belongs to it</summary>

In a substitution $x = g(t)$, $dx$ becomes $g'(t)\,dt$. The derivative of $\sinh t$ is $\cosh t$. In both cases, $g'$ can be written with the value $x$ that you already have.

</details>

<details>
<summary>Hint 2: the other end</summary>

For $x = \frac{b}{1 + e^{-u}}$ the derivative by $u$ is $x \cdot \frac{1}{1 + e^{u}}$. If you write it as $x\left(1 - \frac xb\right)$, you subtract two numbers that are nearly equal.

</details>

## Theory

### When is the area finite?

For $p \ne 1$ the area from 1 to $R$ is $\frac{R^{1-p} - 1}{1 - p}$. If $p > 1$, $R^{1-p}$ tends to 0, and $\frac{1}{p-1}$ is left. If $p < 1$ it grows beyond all bounds, and for $p = 1$ the area is $\ln R$, which grows too, though very slowly.

At 0 it is the other way around. The area from $r$ to 1 is $\frac{1 - r^{1-p}}{1-p}$, which has a limit for $p < 1$ only. So $\frac1x$ is the border on both sides, and belongs to neither of them.

### Why such a crude sum is so good

For a function that is cut off at the ends of an interval, equal slices have an error that comes from the two ends. In a sum over the whole axis there are no ends. For a function that is smooth and dies out in both directions, the errors of the slices cancel almost completely: halving $h$ does not divide the error by 4 or 16, but doubles the *number* of right digits.

The substitution makes such a function out of nearly everything. For large $t$, $\frac\pi2 \sinh t$ grows like $e^t$, and $x$ like $e^{e^t}$. A function that falls like $\frac{1}{x^2}$, multiplied by $\frac{dx}{dt}$, falls like $e^{-e^t}$, twice exponentially. At $t = 6$ it is far below the smallest float that matters. For $t \to -\infty$, $x$ goes to 0 at the same speed, and even $\frac{1}{\sqrt x}$ does no harm.

## Explanation

For $\frac{1}{1 + x^2}$ the error is $10^{-3}$ with $h = 1$, $10^{-8}$ with $h = \frac12$, and below $10^{-15}$ with $h = \frac14$. The step $\frac{1}{32}$ leaves room for less friendly functions.

In `from_zero`, the values of $x$ near 0 are as small as $10^{-275}$, and the floats store them with all their digits. Near $b$ it would be different: many $t$ give the same float $b$. If the function grew beyond all bounds there, one would have to call it with the distance from $b$ in place of $x$.

This method is from Hidetosi Takahasi and Masatake Mori, 1974. Programs that compute an integral to a thousand digits use it, since each doubling of the work doubles the digits.

A function that waves to and fro without getting smaller fast, such as $\frac{\sin x}{x}$, needs other methods. There the finite area comes from positive and negative parts that cancel.

## Afterwards

<details>
<summary>For which p is the area under 1/xᵖ from 1 to infinity finite?</summary>

For p > 1. It is 1/(p − 1).

</details>

<details>
<summary>For which p is the area under 1/xᵖ from 0 to 1 finite?</summary>

For p < 1. It is 1/(1 − p).

</details>

<details>
<summary>What does a substitution x = g(t) do to an integral?</summary>

∫ f(x) dx becomes ∫ f(g(t)) g′(t) dt. The factor g′ says how much the axis is stretched there.

</details>
