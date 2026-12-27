---
name: math-taylor-series
title: How wrong is it? Ask the next term
tags: [math, taylor-series, numerics]
difficulty: Intermediate
---

## Statement

A processor can add, subtract, multiply and divide. So how does it get a sine? From a polynomial that has the same slopes as the sine at 0, of every order. The more terms, the farther out it fits:

$$\sin x = x - \frac{x^3}{3!} + \frac{x^5}{5!} - \frac{x^7}{7!} + \dots$$

One has to stop somewhere, and then the result is a little wrong. For this series, one knows by how much at most: **the error is smaller than the first term that was left out**.

Write `sine(x, tolerance)`. It adds terms until the next one is, in absolute value, smaller than `tolerance`, and leaves this one out. Return the pair `(value, terms)`: the sum, and how many terms are in it.

### Example

At 0.5, two terms are enough for three digits and seven for sixteen. The error stays below the tolerance each time.

```python
import math

for tolerance in (1e-2, 1e-3, 1e-6, 1e-15):
    value, terms = sine(0.5, tolerance)
    print(terms, f"{abs(value - math.sin(0.5)):.0e}")
```

```text output
2 3e-04
2 3e-04
4 5e-09
7 0e+00
```

### Rules

- `x` is in radians and may be negative. The tests use values between $-10$ and $10$.
- `tolerance` is above 0 and at most 1. If the first term is already smaller, the result is 0 with 0 terms.
- Use only `+`, `-`, `*` and `/`. A factorial such as $25!$ is not needed on the way.

### Hints

<details>
<summary>Hint 1: from one term to the next</summary>

How do you get $\frac{x^5}{5!}$ from $\frac{x^3}{3!}$? With which two numbers do you have to divide, and what do you multiply by?

</details>

<details>
<summary>Hint 2: when to stop</summary>

Compute a term, look at it, and only then decide whether it is added. What has to be true of the term at the head of a `while` loop?

</details>

## Theory

### Where the coefficients come from

Look for a polynomial $c_0 + c_1 x + c_2 x^2 + \dots$ that agrees with $f$ at 0, in its value and in all derivatives. If you differentiate $c_k x^k$ exactly $k$ times, $k!\, c_k$ is left, and at 0 all other terms vanish. So

$$c_k = \frac{f^{(k)}(0)}{k!}$$

The derivatives of the sine at 0 are $0, 1, 0, -1$, and so on again. That gives the series above.

### Why the next term bounds the error

As soon as the terms shrink, with signs that alternate, the sums jump to and fro over the true value: one is too large, the next one too small. The truth always lies between two sums that follow each other, and these differ by the next term.

For other series, the bound comes from the next derivative. If $|f^{(n+1)}|$ is at most $M$ between 0 and $x$, the error of the polynomial of degree $n$ is at most $M \frac{|x|^{n+1}}{(n+1)!}$.

## Explanation

Each term is the last one times $\frac{-x^2}{(2k)(2k+1)}$. This saves work, and no large numbers come up. Computing `x**25` and `25!` and dividing them gives the same number with much more effort.

For $x = 10$, the terms first grow, up to 2,755, and then shrink. The sum is about $-0.54$. So large numbers nearly cancel, and digits get lost: at $x = 30$ the largest term is nearly $10^{12}$, and only about four digits of the result are right. The bound above speaks of the exact sum, not of rounding.

That is why no real program does it this way for large $x$. It first subtracts whole turns, since the sine repeats after $2\pi$, and uses symmetry until $x$ lies between $-\frac{\pi}{4}$ and $\frac{\pi}{4}$. There, about eight terms are enough for all digits of a 64-bit float.

## Afterwards

<details>
<summary>What is the coefficient of $x^k$ in the Taylor series of $f$ at 0, and why?</summary>

$f^{(k)}(0) / k!$. Differentiating $x^k$ exactly $k$ times leaves $k!$, which the division takes away.

</details>

<details>
<summary>The terms of a series shrink and alternate in sign. How large is the error if you stop?</summary>

Smaller than the first term that was left out.

</details>

<details>
<summary>Why does nobody compute the sine of 30 with the plain series?</summary>

Terms of nearly $10^{12}$ have to cancel down to a result of about 1, and the rounding errors of the large terms remain. One subtracts whole turns first.

</details>
