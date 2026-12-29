---
name: limits-takagi
title: A line without a gap and without a slope anywhere (Takagi's function)
tags: [continuity, derivatives, fractals]
difficulty: Advanced
---

## Statement

For a long time it seemed clear that a curve drawn without lifting the pen has a tangent nearly everywhere, with a few corners as exceptions. Then functions were found that are continuous everywhere and have a slope nowhere. This one is from Teiji Takagi, 1903, and a program can compute it exactly.

![The first sums, and the function itself](plot.svg)

Let $s(x)$ be the distance from $x$ to the nearest whole number, a row of teeth. Add teeth that are half as large and twice as many, again and again:

$$T(x) = s(x) + \frac{s(2x)}{2} + \frac{s(4x)}{4} + \frac{s(8x)}{8} + \dots$$

Write three functions, for fractions $x$.

- `takagi(x)` returns $T(x)$ as an exact fraction, although the sum never ends.
- `slope(x, n)` returns the slope of the line between two points of the graph: the ends of the interval of width $2^{-n}$ that contains $x$. These are $\frac{j}{2^n}$ and $\frac{j+1}{2^n}$ with $j = \lfloor 2^n x \rfloor$.
- `tolerance(epsilon)` returns a $\delta > 0$ such that $|T(x) - T(y)| \le \varepsilon$ whenever $|x - y| \le \delta$.

### Example

If $T$ had a slope at $\frac13$, the slopes over smaller and smaller intervals would settle down.

```python
from fractions import Fraction
F = Fraction
print(*[takagi(x) for x in (F(1, 2), F(1, 3), F(1, 5), F(1, 7), F(1, 100))])
print([str(slope(F(1, 3), n)) for n in range(1, 13)])
print([str(slope(F(1, 7), n)) for n in range(1, 13)])
d = tolerance(F(1, 100))
print(0 < d, abs(takagi(F(1, 3)) - takagi(F(1, 3) + d)) <= F(1, 100))
```

```text output
1/2 2/3 8/15 22/49 719/10230
['1', '0', '1', '0', '1', '0', '1', '0', '1', '0', '1', '0']
['1', '2', '1', '2', '3', '2', '3', '4', '3', '4', '5', '4']
True True
```

### Rules

- `x` and `epsilon` are `int` or `Fraction`, and so are all results. No floats.
- `x` may be negative or larger than 1. The denominators in the tests are at most 2000, or powers of 2.
- `n` is 0 or more and at most 60.
- `epsilon` is larger than 0. Every $\delta$ that keeps the promise is accepted, as long as it is at least $\frac{\varepsilon^2}{100}$ for $\varepsilon \le 1$.

### Hints

<details>
<summary>Hint 1: a sum without an end</summary>

For $x = \frac15$, the teeth are looked at in $\frac15, \frac25, \frac45, \frac85, \dots$. Only the part after the point matters. How many different values can there be? What do you do with a sum that repeats itself, each time multiplied by the same factor?

</details>

<details>
<summary>Hint 2: the slope of the sum</summary>

You may compute the slope from two values of `takagi`. Then look at the result: it is always a whole number. Which terms of the sum are 0 at both ends?

</details>

<details>
<summary>Hint 3: a finite and an endless part</summary>

Cut the sum after $n$ terms. How much can all the later terms together contribute at most? And how steep can the first $n$ terms be?

</details>

## Theory

### There is no slope

On the interval from $\frac{j}{2^n}$ to $\frac{j+1}{2^n}$, the terms from number $n$ on are 0 at both ends, because $2^n x$ is a whole number there. Each of the first $n$ terms is a straight line in the interval, with the slope $+1$ or $-1$: the teeth are $2^k$ times as steep, and are divided by $2^k$. So the slope over the interval is a sum of $n$ numbers $\pm 1$.

Going from $n$ to $n + 1$ adds one more number, $+1$ or $-1$. So two slopes in a row always differ by exactly 1. A sequence whose steps have the size 1 has no limit. But if $T$ had a slope at $x$, the slopes over intervals that contain $x$ and shrink to it would tend to this number. So there is none, at no $x$.

### There is no gap

All terms from number $n$ on together are at least 0 and at most $\frac12 \left( \frac{1}{2^n} + \frac{1}{2^{n+1}} + \dots \right) = \frac{1}{2^n}$. The first $n$ terms have a slope of at most $n$ in each direction. So for all $x$ and $y$

$$|T(x) - T(y)| \le n\,|x - y| + \frac{1}{2^n}$$

Given $\varepsilon$, choose $n \geq 1$ so large that $\frac{1}{2^n} \le \frac\varepsilon2$, and then $\delta = \frac{\varepsilon}{2n}$. Both parts are at most $\frac\varepsilon2$. This $\delta$ works for all $x$ at once.

## Explanation

If $x = \frac pq$, the part after the point of $2^k x$ is one of $\frac0q, \frac1q, \dots, \frac{q-1}{q}$. So sooner or later a value comes back, and from there on everything repeats. If the repeating part begins at term $a$ and has the length $m$, and its terms add up to $P$, the whole tail is

$$P + \frac{P}{2^m} + \frac{P}{4^m} + \dots = \frac{P}{1 - 2^{-m}}$$

It is the same argument that shows that every fraction has [digits that repeat](numbers-repeating-digits). The largest value of $T$ is $\frac23$, and it is taken at $\frac13$.

Karl Weierstrass shocked his colleagues in 1872 with the first example of this kind that was widely known. Today such curves are everywhere: the path of a particle in Brownian motion has no speed at any moment, and share prices are modeled in the same way.

## Afterwards

<details>
<summary>Is every continuous function differentiable, at least somewhere?</summary>

No. There are functions that are continuous everywhere and differentiable nowhere, such as Takagi's.

</details>

<details>
<summary>Why can the slopes of Takagi's function not settle down?</summary>

From one interval to the next smaller one, the slope changes by exactly 1, up or down.

</details>

<details>
<summary>And the other way around: is every differentiable function continuous?</summary>

Yes. If the slope has a limit, the change of the value is about slope times distance, and tends to 0.

</details>
