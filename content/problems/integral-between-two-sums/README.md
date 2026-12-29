---
name: integral-between-two-sums
title: An area with a guarantee (lower and upper sums)
tags: [integrals, exact arithmetic, numerics]
difficulty: Intermediate
---

## Statement

How large is the area under $\frac1x$ between 1 and 2? A computer algebra system says $\ln 2$ and prints digits. Here you find it with rectangles, and get something better than digits: two fractions, and a proof that the area lies between them.

![Six rectangles below the curve and six that reach above it](plot.svg)

Cut the interval from $a$ to $b$ into $n$ slices of the same width. If the function only rises or only falls, its smallest and its largest value in a slice are at the two ends. So one knows a rectangle that lies below the curve and one that covers it. Write three functions. The function `f` is given as a Python function that returns exact values.

- `bounds(f, a, b, n)` returns `(low, high)`, the sum of the lower and the sum of the upper rectangles.
- `slices(f, a, b, gap)` returns the smallest $n$ for which `high - low` is at most `gap`.
- `bounds_with_turns(f, places, n)` is for functions that rise and fall. `places` begins with $a$ and ends with $b$, and between two neighbors in the list the function only rises or only falls. Each of these pieces gets $n$ slices. It returns `(low, high)` for the whole area.

### Example

The area under $\frac1x$, then the number of slices that give six digits. Last the area under $x(1 - x)$ from 0 to 1, which is $\frac16$. The top is at $\frac12$.

```python
from fractions import Fraction
F = Fraction
f = lambda x: 1 / F(x)
low, high = bounds(f, 1, 2, 4)
print(low, high)
low, high = bounds(f, 1, 2, 500)
print(float(low), float(high))
print(slices(f, 1, 2, F(1, 10**6)))
print(*map(float, bounds_with_turns(lambda x: x * (1 - x), [0, F(1, 2), 1], 100)))
```

```text output
533/840 319/420
0.6926474305598204 0.6936474305598203
500000
0.1654125 0.1679125
```

### Rules

- `f` gets an `int` or a `Fraction` and returns one of them. All results are exact, without floats.
- $a < b$, $n \ge 1$, and `gap` is larger than 0. `f` may have negative values. Then an area below the axis counts as negative, and "lower" still means the smaller value.
- `f` rises or falls between $a$ and $b$, or is constant. You have to find out which.
- `slices` calls `f` at most twice, and returns 1 if one slice is enough.

### Hints

<details>
<summary>Hint 1: the same values twice</summary>

If $f$ rises, the lower sum uses the left ends of the slices, and the upper sum the right ends. Which values appear in both?

</details>

<details>
<summary>Hint 2: the difference</summary>

Subtract the two sums. Nearly everything cancels. Which two values are left?

</details>

## Theory

### The guarantee

In a slice of width $h$, the values of $f$ lie between those at the two ends, because $f$ only rises or only falls. So the area over this slice lies between the smaller value times $h$ and the larger value times $h$. Adding this up for all slices gives

$$\text{low} \le \int_a^b f(x)\,dx \le \text{high}$$

This is no approximation with an unknown error. Both numbers are exact fractions, and the inequality is a theorem.

### How wide is the gap?

Let $f$ rise, and let $x_0 = a, x_1, \dots, x_n = b$ be the ends of the slices. Then

$$\text{high} - \text{low} = h \sum_{i=1}^n f(x_i) - h \sum_{i=0}^{n-1} f(x_i) = h\,\big(f(b) - f(a)\big) = \frac{(b - a)\,\big(f(b) - f(a)\big)}{n}$$

One can see it in the picture: push the small rectangles between the two sums to one side, and they form a tower of width $h$ and height $|f(b) - f(a)|$.

So the gap is as small as you like, if $n$ is large enough. This is the definition of the integral: a function has one if lower and upper sums can be brought as close together as one wants. For a function that only rises or only falls, this is hereby proved, even if it jumps.

## Explanation

`bounds` adds the values at the inner points once, since they belong to both sums. The value at one end is then added for one sum, and the value at the other end for the other. `min` and `max` of the two ends make the direction irrelevant.

Six digits need half a million slices. The gap shrinks like $\frac1n$, so one more digit costs ten times as much. The mean of `low` and `high` is much closer to the truth than the gap suggests: with 500 slices it is wrong by only $2.5 \cdot 10^{-7}$. That mean is the trapezoid rule. It is the better estimate, but it proves less.

`bounds_with_turns` shows what is needed for a proof about any function: one has to know where it turns. From values at some points alone one can never know that it does nothing wild in between.

## Afterwards

<details>
<summary>What are the lower and the upper sum of an integral?</summary>

The interval is cut into slices. In each, the smallest value of the function times the width counts for the lower sum, and the largest value for the upper one.

</details>

<details>
<summary>How large is the gap between them for a function that only rises, with n equal slices?</summary>

(b − a) · (f(b) − f(a)) / n.

</details>

<details>
<summary>When does a function have an integral, according to Riemann?</summary>

If lower and upper sums can be brought as close to each other as one wants.

</details>
