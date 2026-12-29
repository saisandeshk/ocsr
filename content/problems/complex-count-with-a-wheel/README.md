---
name: complex-count-with-a-wheel
title: Counting with a wheel (roots of unity as a sieve)
tags: [complex numbers, combinatorics, polynomials]
difficulty: Advanced
---

## Statement

How many subsets of $\{1, 2, \dots, 40\}$ have a sum that is divisible by 5? There are $2^{40}$ subsets, too many to go through. The answer comes from an unexpected side: five points on a circle in the complex plane, and a polynomial that is evaluated at these points only.

The $m$-th roots of unity are the $m$ numbers with $z^m = 1$. They stand on the circle with radius 1 like the seats of a wheel, beginning with 1: $\omega^0, \omega^1, \dots, \omega^{m-1}$ with $\omega = \cos\frac{2\pi}{m} + i \sin\frac{2\pi}{m}$. Write three functions.

- `wheel(m)` returns these $m$ numbers in this order.
- `every(f, m, r)` gets a polynomial $f(x) = c_0 + c_1 x + c_2 x^2 + \dots$ as a function that one can call with a complex number. It returns the sum of those coefficients $c_k$ for which $k$ leaves the remainder $r$ when divided by $m$.
- `subsets(n, m)` returns how many subsets of $\{1, \dots, n\}$ have a sum divisible by $m$. The empty set has the sum 0 and counts.

### Example

In $f(x) = 1 + 2x + 3x^2 + 4x^3 + 5x^4$, the coefficients with even powers have the sum 9. Then every third number in a row of Pascal's triangle, and the subsets.

```python
f = lambda x: 1 + 2 * x + 3 * x**2 + 4 * x**3 + 5 * x**4
print(round(every(f, 2, 0).real, 9), round(every(f, 2, 1).real, 9))
print([round(every(lambda x: (1 + x) ** 10, 3, r).real) for r in range(3)])
print(subsets(4, 5), subsets(40, 5), 2**40 / 5)
```

```text output
9.0 6.0
[341, 341, 342]
4 219902325760 219902325555.2
```

### Rules

- `every` calls `f` at most `m` times, and knows nothing else about it. The coefficients may be complex.
- `every` returns a complex number, and an error of $10^{-9}$ relative to the size of the coefficients is allowed.
- $1 \le m \le 60$ and $0 \le r < m$.
- `subsets` returns an `int`, exactly. In the tests, $n \le 40$, so the floats have enough digits. No loop over the sums and none over the subsets: `subsets` uses `every`.

### Hints

<details>
<summary>Hint 1: the sum around the wheel</summary>

Take $\omega^k$ for a fixed $k$ and add up $\left(\omega^{k}\right)^j$ for all seats $j$. What comes out if $k$ is a multiple of $m$, and what if not?

</details>

<details>
<summary>Hint 2: another remainder than 0</summary>

If you multiply $f(x)$ by $x^{m - r}$, which coefficients move to the powers that are multiples of $m$?

</details>

<details>
<summary>Hint 3: a polynomial that counts</summary>

Multiply out $(1 + x)(1 + x^2)(1 + x^3)$. Each term comes from a choice in each bracket. What does the power say about this choice?

</details>

## Theory

### The wheel cancels all but one kind

Let $z = \omega^k$. If $k$ is a multiple of $m$, then $z = 1$, and the sum over the wheel is $1 + 1 + \dots + 1 = m$. If not, $z \ne 1$, and the geometric sum gives

$$1 + z + z^2 + \dots + z^{m-1} = \frac{z^m - 1}{z - 1} = 0$$

because $z^m = 1$. So if one evaluates $f$ on all seats and takes the mean, every power that is not a multiple of $m$ vanishes:

$$\frac1m \sum_{j=0}^{m-1} f(\omega^j) = \sum_k c_k \cdot \frac1m \sum_{j=0}^{m-1} \omega^{jk} = c_0 + c_m + c_{2m} + \dots$$

For the remainder $r$, each value is multiplied by $\omega^{-jr}$ first. This shifts all powers by $r$.

### A polynomial for the subsets

In the product $(1 + x)(1 + x^2) \cdots (1 + x^n)$, one chooses from each bracket either 1 or $x^k$. This is a subset, and the product of the choices is $x$ to the power of its sum. After multiplying out, the coefficient of $x^s$ is the number of subsets with the sum $s$. One never multiplies out. One only needs the values of the product on the wheel.

For $m = 5$ and $n$ divisible by 5 the result can even be written down. On each seat but the first, the five factors run through $(1 + 1)(1 + \omega)(1 + \omega^2)(1 + \omega^3)(1 + \omega^4) = 2$. So the number is

$$\frac{1}{5} \left( 2^n + 4 \cdot 2^{n/5} \right)$$

## Explanation

The first seat, $x = 1$, gives $2^n$, and this is nearly everything. The other seats add the small correction by which the count differs from a fifth.

`every` is the same as one line of the discrete Fourier transform. There, one takes the coefficients and gets the values on the wheel, and back. When $m$ is larger than the degree, each remainder belongs to a single coefficient, and `every` reads it off, only from values of $f$. In this way large numbers and long polynomials are multiplied: values on the wheel can be multiplied one by one.

Floats limit the method here. For exact results with huge numbers, one takes a wheel in another world: the numbers modulo a prime have roots of unity too, and no rounding.

The numbers of Pascal's triangle in the example, 341, 341 and 342, always differ by at most 1, in every row. The reason is that $|1 + \omega| = 1$ for the third roots of unity.

## Afterwards

<details>
<summary>What is the sum of all m-th roots of unity?</summary>

It is 0 for m > 1. The arrows point evenly in all directions.

</details>

<details>
<summary>How do you get the sum of every third coefficient of a polynomial?</summary>

Evaluate it at the three cube roots of 1 and take the mean.

</details>

<details>
<summary>Which polynomial counts the subsets of {1, …, n} by their sum?</summary>

The product of all (1 + xᵏ) for k from 1 to n.

</details>
