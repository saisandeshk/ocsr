---
name: limits-beyond-the-table
title: A limit that no table shows (0/0, computed exactly)
tags: [limits, polynomials, exact arithmetic]
difficulty: Intermediate
---

## Statement

To guess a limit, one makes a table: put in numbers closer and closer to the point, and see where the values go. The closer the better, one should think. The table in the example comes close to 1.5, then it goes wrong, and in the end it says 1. One line later it would stop with a division by zero. The computer cannot see the limit. The algebra can.

The function is $\frac{p(x)}{q(x)}$ with two polynomials, given as lists of coefficients, `[c0, c1, c2]` for $c_0 + c_1 x + c_2 x^2$. At the point $a$, both may be 0. Write two functions.

- `leading(coefficients, a)` returns the pair $(m, b)$ such that near $a$ the polynomial behaves like $b\,(x - a)^m$. That is, in powers of $h = x - a$, the first coefficient that is not 0 is $b$, and it belongs to $h^m$.
- `limit(p, q, a)` returns the limit of $\frac{p(x)}{q(x)}$ when $x$ tends to $a$: a number, or `math.inf` or `-math.inf` if the values grow beyond all bounds with the same sign on both sides, or `None` if both sides disagree.

### Example

The table is for $\dfrac{x^3 - 3x + 2}{x^3 - x^2 - x + 1}$ near 1. The exact limit is below it, and then the other kinds of results.

```python
def table(k):
    x = 1 + 10**-k
    return (x**3 - 3 * x + 2) / (x**3 - x**2 - x + 1)
print([round(table(k), 6) for k in range(1, 9)])
print(leading([2, -3, 0, 1], 1), leading([1, -1, -1, 1], 1))
print(limit([2, -3, 0, 1], [1, -1, -1, 1], 1))
print(limit([1], [0, 0, 1], 0), limit([1], [0, 1], 0), limit([0, 0, 1], [0, 1], 0))
```

```text output
[1.47619, 1.497512, 1.49975, 1.499975, 1.499998, 1.500167, 1.511111, 1.0]
(2, 3) (2, 2)
3/2
inf None 0
```

### Rules

- All numbers are `int` or `Fraction`, and so is a finite result. No floats but the two infinities.
- `q` and the polynomial in `leading` are not the zero polynomial. `p` may be: then the limit is 0.
- The lists may end with zeros. The degree is at most 30.

### Hints

<details>
<summary>Hint 1: look from the point a</summary>

If a polynomial is 0 at $a$, it can be divided by $x - a$ without a remainder. How often can you do that? What is the value at $a$ of what is left?

</details>

<details>
<summary>Hint 2: two powers</summary>

Near $a$, the quotient behaves like $\frac{b\,h^m}{c\,h^n}$. Which cases are there for $m$ and $n$? And what is the sign of $h^{m-n}$ on both sides of 0?

</details>

## Theory

### The factor that both have in common

If $p(a) = 0$, then $p(x) = (x - a)\,p_1(x)$ with another polynomial $p_1$. Repeat this until the value at $a$ is not 0 anymore: $p(x) = (x - a)^m\, \tilde p(x)$ with $\tilde p(a) = b \ne 0$. Do the same with $q$. For $x \ne a$,

$$\frac{p(x)}{q(x)} = (x - a)^{m - n}\, \frac{\tilde p(x)}{\tilde q(x)}$$

and the last fraction tends to $\frac{b}{c}$, since polynomials are continuous and $c \neq 0$. A limit never asks for the value at $a$ itself, and this is why one may cancel. So:

- if $m > n$, the limit is 0;
- if $m = n$, it is $\frac bc$;
- if $m < n$, the values grow beyond all bounds. For even $n - m$, $h^{m-n}$ is positive on both sides, and the sign of $\frac bc$ decides. For odd $n - m$, the two sides go in opposite directions, and there is no limit.

### Why the table fails

In the example, the top is $(x-1)^2 (x + 2)$ and the bottom is $(x-1)^2 (x + 1)$. For $x = 1 + 10^{-8}$, both are about $10^{-16}$. But the computer adds up $1 - 3 + 2$, numbers of ordinary size with a rounding error of about $10^{-16}$ each. The result consists of rounding errors only. One gets a better value from $10^{-4}$ than from $10^{-8}$.

## Explanation

`leading` divides by $x - a$ with Horner's rule: the running values are the coefficients of the quotient, and the last one is the remainder, which is the value at $a$. As long as this is 0, the quotient takes the place of the polynomial. With `Fraction` it is a certain 0. With floats one would have to ask whether $10^{-17}$ is meant to be 0, and there is no right answer to that.

The two numbers $(m, b)$ are all that a limit can see of a polynomial. The same idea works for other functions: near 0, $1 - \cos x$ behaves like $\frac{x^2}{2}$, so $\frac{1 - \cos x}{x^2}$ tends to $\frac12$. In floats, this quotient is 0 for $x = 10^{-9}$. L'Hôpital's rule does the same with derivatives, one order at a time.

How to write a formula so that floats do not lose the digits is a subject of its own. Often it is enough to cancel by hand before computing: $\frac{x + 2}{x + 1}$ has no trouble at 1.

## Afterwards

<details>
<summary>What can the limit be if top and bottom both tend to 0?</summary>

Anything: any number, infinity, or nothing at all. It depends on which of the two goes to 0 faster.

</details>

<details>
<summary>Why may one cancel x − a in a limit for x → a?</summary>

The limit looks only at x that are not equal to a, and for these, x − a is not 0.

</details>

<details>
<summary>Why does a table with numbers very close to a give wrong values?</summary>

Top and bottom are tiny differences of ordinary numbers. The rounding errors of these numbers are as large as the differences.

</details>
