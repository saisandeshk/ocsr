---
name: limits-epsilon-delta
title: Winning the game of epsilon and delta, on both sides
tags: [limits, polynomials, exact arithmetic]
difficulty: Advanced
---

## Statement

The definition of a limit is a game. You claim that $f(x)$ comes close to $L$ when $x$ comes close to $a$. Your opponent names a tolerance $\varepsilon > 0$. You answer with a distance $\delta > 0$, and you win if $|f(x) - L| \le \varepsilon$ for *every* $x$ with $0 < |x - a| \le \delta$. The claim is true if you can win against every $\varepsilon$. So a proof is a program that gets $\varepsilon$ and returns $\delta$.

A polynomial $c_0 + c_1 x + c_2 x^2 + \dots$ is the list of its coefficients. You play both sides. Write three functions.

- `shift(coefficients, a)` returns the coefficients $b_0, b_1, \dots$ of the same polynomial, written with the distance $h$ from $a$: $f(a + h) = b_0 + b_1 h + b_2 h^2 + \dots$
- `delta(coefficients, a, epsilon)` returns a winning answer for the claim that the polynomial tends to $f(a)$ when $x$ tends to $a$.
- `refute(limit, delta)` is for the opponent. Somebody claims that $\sin\frac1x$ tends to `limit` when $x$ tends to 0. You have named $\varepsilon = \frac12$ and got the answer `delta`. Return an $x$ with $0 < x \le \delta$ and $\left|\sin\frac1x - \text{limit}\right| \ge \frac12$.

### Example

For $f(x) = x^2$ near 3 one has $f(3 + h) = 9 + 6h + h^2$. A valid answer must hold on both sides, and the farthest points are the first to look at.

```python
from fractions import Fraction
from math import sin
print(shift([0, 0, 1], 3))
for epsilon in (100, 1, Fraction(1, 1000)):
    d = delta([0, 0, 1], 3, epsilon)
    print(d, (3 + d) ** 2 - 9 <= epsilon, 9 - (3 - d) ** 2 <= epsilon)
x = refute(0.3, 1e-4)
print(0 < x <= 1e-4, abs(sin(1 / x) - 0.3) >= 0.5)
```

```text output
[9, 6, 1]
1 True True
1/7 True True
1/7000 True True
True True
```

### Rules

- For `shift` and `delta`, all numbers are `int` or `Fraction`, and so are the results. No floats. `shift` returns as many coefficients as it gets.
- The list has at least one entry. $\varepsilon$ is larger than 0 and can be very small or very large. $\delta$ has to be larger than 0.
- Every valid $\delta$ is accepted, not only the largest one. The tests look for an $x$ that defeats it.
- For `refute`, `limit` is any float, and `delta` is a float between $10^{-6}$ and 1000. The result is a float.

### Hints

<details>
<summary>Hint 1: shifting with Horner's rule</summary>

$f(x) = c_0 + x\,(c_1 + x\,(c_2 + \dots))$. Put $x = a + h$ and start from the innermost bracket. In each step you multiply a polynomial in $h$ by $(a + h)$ and add a number.

</details>

<details>
<summary>Hint 2: a bound without powers</summary>

$f(a + h) - f(a) = b_1 h + b_2 h^2 + \dots$. If you promise from the beginning that $|h| \le 1$, how large can $|h|^k$ be, compared with $|h|$?

</details>

<details>
<summary>Hint 3: where the sine is 1 and −1</summary>

For which $x$ is $\sin\frac1x = 1$, and are there such $x$ below every $\delta$? A single number cannot be close to both 1 and $-1$.

</details>

## Theory

### A winning answer for every polynomial

With $b_k$ from `shift`, and for $|h| \le 1$,

$$|f(a + h) - f(a)| \le |b_1||h| + |b_2||h|^2 + \dots \le |h| \cdot \underbrace{\left(|b_1| + |b_2| + \dots\right)}_{S}$$

since $|h|^k \le |h|$. If in addition $|h| \le \frac{\varepsilon}{S}$, this is at most $\varepsilon$. So

$$\delta = \min\left(1, \frac{\varepsilon}{S}\right)$$

wins against every $\varepsilon$. This one line proves that all polynomials are continuous everywhere. For a constant, $S = 0$, and every $\delta$ wins.

It is not the largest $\delta$, and it need not be. The definition asks only that there is one.

### Why the sine of 1/x has no limit at 0

$\sin\frac1x$ is 1 at $x = \frac{1}{\pi/2 + 2\pi k}$ and $-1$ at $x = \frac{1}{3\pi/2 + 2\pi k}$, for every whole number $k \ge 0$. Both sequences go to 0. So below each $\delta$, the function still takes the values 1 and $-1$. The distance from $L$ to 1 and the distance from $L$ to $-1$ add up to at least 2. So one of them is at least 1, and this is more than $\varepsilon = \frac12$.

To win, the opponent needs one good $\varepsilon$. You would have needed an answer to all of them.

## Explanation

`shift` is Horner's rule with polynomials. The loop keeps the coefficients in $h$ of the inner bracket. Multiplying by $a + h$ multiplies each by $a$ and adds the one before. The numbers $b_k$ are the derivatives, divided by factorials: $b_1 = f'(a)$, $b_2 = \frac{f''(a)}{2}$, and so on. That is Taylor's formula, and for a polynomial it is exact.

The order of the words in the definition decides everything: *for every $\varepsilon$ there is a $\delta$*. In a program, $\varepsilon$ is an argument and $\delta$ is the result, so $\delta$ may depend on $\varepsilon$, and never the other way around.

Karl Weierstrass taught this definition in the 1860s. Before him, one spoke of quantities that are "infinitely small", and even good mathematicians drew wrong conclusions from it.

## Afterwards

<details>
<summary>What does it mean that f(x) tends to L when x tends to a?</summary>

For every ε > 0 there is a δ > 0 such that |f(x) − L| ≤ ε for all x with 0 < |x − a| ≤ δ.

</details>

<details>
<summary>What does one have to show if there is no limit?</summary>

For each L there is one ε for which no δ works: however small δ is, some x within δ has a value farther than ε from L.

</details>

<details>
<summary>Why does the definition say 0 < |x − a|?</summary>

The value at a itself does not matter. The function may even be undefined there, as sin(1/x) is at 0.

</details>
