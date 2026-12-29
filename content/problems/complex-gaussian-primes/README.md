---
name: complex-gaussian-primes
title: Five is not a prime anymore, and which numbers are two squares (Gaussian integers)
tags: [complex numbers, number theory, primes]
difficulty: Advanced
---

## Statement

In the grid of the complex numbers $a + bi$ with whole $a$ and $b$, five can be taken apart: $5 = (2 + i)(2 - i)$. Seven cannot. This is no curiosity. It decides which primes are a sum of two squares, $5 = 2^2 + 1^2$, and finds the two squares even for a prime with thirty digits, where no search would come to an end.

The number $a + bi$ is stored as the pair `(a, b)` of two `int`s. Its *norm* is $N(a + bi) = a^2 + b^2$, the square of its length. Write three functions.

- `divide(z, w)` returns a pair `(q, r)`, quotient and remainder, with $z = q\,w + r$ and $N(r) \le \frac12 N(w)$.
- `gcd(z, w)` returns a greatest common divisor: a number that divides both, and has the largest norm of all that do.
- `two_squares(p)` returns `(a, b)` with $0 < a \le b$ and $a^2 + b^2 = p$ for a prime $p$, or `None` if there are no such numbers.

### Example

A division with a remainder. Then 5 and $2 + i$ have a common divisor. Then some primes, among them one with 31 digits.

```python
print(divide((27, -23), (8, 1)))
print(gcd((5, 0), (3, 4)))
for p in (2, 5, 7, 13, 1009, 1_000_003):
    print(p, two_squares(p))
print(two_squares(10**30 + 57))
```

```text output
((3, -3), (0, -2))
(2, 1)
2 (1, 1)
5 (1, 2)
7 None
13 (2, 3)
1009 (15, 28)
1000003 None
(407947858332109, 913005227193276)
```

### Rules

- Compute with whole numbers only. The numbers can have a hundred digits, and a float does not hold them.
- `w` is not 0 in `divide`. If there are several nearest quotients, any of them is accepted.
- In `gcd` at least one of the two is not 0. With $g$ also $-g$, $ig$ and $-ig$ are greatest common divisors. Return the one with $a > 0$ and $b \ge 0$.
- `two_squares` is only called for primes, and has to be fast for primes with 60 digits.

### Hints

<details>
<summary>Hint 1: the nearest point of the grid</summary>

$\frac zw = \frac{z \bar w}{N(w)}$. The bottom is a whole number, so you divide two whole numbers by another one, and round each to the nearest. How do you round $\frac ab$ to the nearest whole number with `//`?

</details>

<details>
<summary>Hint 2: Euclid</summary>

For whole numbers, `gcd(a, b)` is `gcd(b, a % b)`, until the remainder is 0. What of this is different here?

</details>

<details>
<summary>Hint 3: from a root of −1 to two squares</summary>

If a whole number $x$ satisfies $x^2 \equiv -1 \pmod p$, then $p$ divides $x^2 + 1 = (x + i)(x - i)$, but neither of the two factors. So what do $p$ and $x + i$ have in common? And to find $x$: for half of all $g$ below $p$, $g^{(p-1)/2} \equiv -1$. `pow(g, e, p)` is fast.

</details>

## Theory

### Division with a small remainder

The exact quotient $\frac zw$ lies somewhere in a square of the grid. The nearest corner $q$ is at most $\frac12$ away in each direction, so $N\!\left(\frac zw - q\right) \le \frac14 + \frac14 = \frac12$. The norm of a product is the product of the norms, because lengths multiply. So $N(r) = N(z - qw) \le \frac12 N(w)$.

The remainder is always smaller than the divisor. Therefore Euclid's algorithm comes to an end, and everything that follows from it holds in the grid as well: a prime that divides a product divides one of the factors, and every number has only one factorization, up to factors $\pm 1, \pm i$.

### Which primes fall apart

Squares leave the remainder 0 or 1 when divided by 4. So a sum of two squares never leaves 3, and the primes 3, 7, 11, 19 are out.

Let $p$ leave the remainder 1. Among the numbers below $p$, $g^{p-1} \equiv 1$ holds for all (Fermat), and $h = g^{(p-1)/2}$ is a square root of 1, so $h \equiv \pm 1$. It is $-1$ for half of them, since a polynomial equation of degree $\frac{p-1}{2}$ has at most that many solutions. Take such a $g$ and $x = g^{(p-1)/4}$, then $x^2 \equiv -1$.

Now $p$ divides $(x + i)(x - i)$. If $p$ stayed prime in the grid, it would divide $x + i$ or $x - i$, but $\frac{x}{p} \pm \frac{i}{p}$ is not in the grid. So $p = zw$ with two factors, neither of them of norm 1. The norms multiply to $p^2$, so each is $p$: $a^2 + b^2 = p$. The factor is the greatest common divisor of $p$ and $x + i$.

## Explanation

`divide` rounds with $\left\lfloor \frac{2a + n}{2n} \right\rfloor$, which is $\frac an + \frac12$, rounded down. It is right for negative numbers too, because `//` always rounds down.

`gcd` needs few steps, as each one makes the norm at least twice smaller. For a prime with 60 digits the norms begin with 120 digits, about 400 binary ones, and so at most about 400 steps are needed. In practice there are far fewer.

A number that is no prime is a sum of two squares if and only if each prime factor with remainder 3 appears an even number of times. The reason is the product: $(a^2 + b^2)(c^2 + d^2)$ is the norm of $(a + bi)(c + di)$, and so again a sum of two squares.

Fermat stated the theorem in a letter on Christmas Day 1640. Carl Friedrich Gauss introduced this grid in 1832.

## Afterwards

<details>
<summary>Which primes are a sum of two squares?</summary>

2, and all that leave the remainder 1 when divided by 4.

</details>

<details>
<summary>What is the norm of a + bi, and why is it useful?</summary>

It is a² + b². It is a whole number, and the norm of a product is the product of the norms. So statements about factors become statements about whole numbers.

</details>

<details>
<summary>Why does Euclid's algorithm work in the grid?</summary>

There is a division whose remainder has at most half the norm of the divisor, so the remainders reach 0.

</details>
