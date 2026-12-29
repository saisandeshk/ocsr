---
name: shape-two-adic
title: Where 1 + 2 + 4 + 8 + … ends at −1 (another distance between numbers)
tags: [metric spaces, number theory, bits]
difficulty: Advanced
---

## Statement

How far apart are two numbers? The usual answer is $|x - y|$. But anything that follows three laws may be called a distance, and there is a quite different one, in which two numbers are close if their difference can be divided by 2 many times. In this distance the sum $1 + 2 + 4 + 8 + \dots$ comes closer and closer to $-1$. That sounds like a joke, and yet every computer stores $-1$ in this way.

Let $p$ be a prime number. Every fraction except 0 can be written as $p^k \cdot \frac{a}{b}$, where $p$ divides neither $a$ nor $b$, and $k$ is a whole number, possibly negative. Its *size* is $|x|_p = p^{-k}$, and $|0|_p = 0$. The distance of two fractions is the size of their difference. Write three functions.

- `is_distance(points, d)` checks the three laws for a function `d(x, y)` on a list of points: $d(x, y) = 0$ if and only if $x = y$; $d(x, y) = d(y, x)$; and $d(x, z) \le d(x, y) + d(y, z)$. It also checks that no value is negative. It returns `True` or `False`.
- `size(x, p)` returns $|x|_p$ as a `Fraction`.
- `digits(x, p, n)` gets a fraction whose denominator $p$ does not divide. It returns the only list of $n$ digits $c_0, \dots, c_{n-1}$ between 0 and $p - 1$ with

$$\left| x - (c_0 + c_1 p + c_2 p^2 + \dots + c_{n-1} p^{n-1}) \right|_p \le p^{-n}$$

### Example

The numbers 1, 1025 and 2 with the size for $p = 2$. Then the partial sums of $1 + 2 + 4 + \dots$ and how far they are from $-1$. Then digits of $-1$ and of $\frac{1}{3}$.

```python
from fractions import Fraction
print(size(1025 - 1, 2), size(2 - 1, 2), size(Fraction(3, 8), 2))
print(*[size(2**n - 1 - (-1), 2) for n in range(1, 7)])
print(digits(-1, 2, 8), digits(Fraction(1, 3), 2, 8))
points = [Fraction(a, b) for a in range(-4, 5) for b in (1, 2, 3)]
print(is_distance(list(set(points)), lambda x, y: size(x - y, 2)))
print(is_distance([0, 1, 2], lambda x, y: (x - y) ** 2))
```

```text output
1/1024 1 8
1/2 1/4 1/8 1/16 1/32 1/64
[1, 1, 1, 1, 1, 1, 1, 1] [1, 1, 0, 1, 0, 1, 0, 1]
True
False
```

### Rules

- `x` is an `int` or a `Fraction`, positive, negative or 0. `p` is a prime number. The results of `size` are exact.
- The points in `is_distance` are different from each other, at most 40, and `d` returns `int` or `Fraction`.
- `digits` works for $n$ up to 200.

### Hints

<details>
<summary>Hint 1: the first digit</summary>

$x - c_0$ has to be divisible by $p$. For a fraction $\frac{a}{b}$ this means that $p$ divides the numerator of $\frac{a}{b} - c_0$. There are only $p$ candidates, or you can use the reciprocal of $b$ modulo $p$.

</details>

<details>
<summary>Hint 2: all other digits</summary>

After the first digit, look at $\frac{x - c_0}{p}$. Its first digit is the second digit of $x$.

</details>

## Theory

### It is a distance, and more than that

If $p^k$ divides $x$ and $y$, then it divides $x + y$. In terms of the size:

$$|x + y|_p \le \max(|x|_p, |y|_p)$$

For fractions one brings both to a denominator without $p$ and multiplies by a power of $p$, and the same holds. The maximum is at most the sum, so the third law is true, with room to spare. The other two are clear: only 0 has the size 0, and $x$ and $-x$ have the same one.

The stronger law has strange consequences. *Every triangle has two equal sides, and the third is not longer.* Suppose $|x| < |y|$. Then $|x + y| \le |y|$. But also $y = (x + y) - x$, so $|y| \le \max(|x + y|, |x|)$, and as $|x|$ is too small, $|y| \le |x + y|$. Together $|x + y| = |y|$. And in a ball, every point is a center.

### The sum of the powers of two

The partial sums are $1 + 2 + \dots + 2^{n-1} = 2^n - 1$. Their distance from $-1$ is

$$\left| 2^n - 1 - (-1) \right|_2 = |2^n|_2 = 2^{-n}$$

and this goes to 0. So in this distance the sum has the value $-1$. It is the formula $\frac{1}{1 - q}$ of the geometric series for $q = 2$, and it holds here because $|2|_2 = \frac{1}{2}$ is less than 1. For the usual distance, the same series runs away.

## Explanation

The eight digits of $-1$ are eight ones. A computer with 8 bits stores $-1$ as `11111111`, for exactly this reason: when 1 is added, all digits turn to 0, and the carry falls off at the end. A computer counts modulo $2^{8}$, and that is to say, it knows numbers up to a distance of $2^{-8}$.

The digits of $\frac{1}{3}$ are of use too. Read as a number with 32 bits, they are $2{,}863{,}311{,}531$. Multiply it by 3, and modulo $2^{32}$ you get 1. When a compiler knows that a number is divisible by 3, it multiplies by this number, as that is faster than a division.

For every prime there is such a distance. If one fills the gaps between the fractions, as one does with the usual distance to get the real numbers, one gets the $p$-adic numbers. Kurt Hensel described them in 1897. A theorem of Alexander Ostrowski says that these and the usual size, together with powers of them, are the only ones for fractions in which $|x y| = |x| |y|$ holds, apart from the one that gives every number except 0 the size 1.

## Afterwards

<details>
<summary>Which three laws make a function of two points a distance?</summary>

It is 0 exactly for equal points, it is the same in both directions, and a detour is never shorter: d(x, z) ≤ d(x, y) + d(y, z).

</details>

<details>
<summary>When are two whole numbers close in the 2-adic distance?</summary>

If their difference is divisible by a high power of 2. That is, if they agree in many of their last binary digits.

</details>

<details>
<summary>Why does 1 + 2 + 4 + 8 + … have the value −1 in this distance?</summary>

The partial sum with n terms is 2ⁿ − 1. It differs from −1 by 2ⁿ, and this has the size 2⁻ⁿ, which goes to 0.

</details>
