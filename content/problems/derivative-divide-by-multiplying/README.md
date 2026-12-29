---
name: derivative-divide-by-multiplying
title: Divide with nothing but multiplication (Newton's method)
tags: [calculus, numerics, bits]
difficulty: Intermediate
---

## Statement

A circuit that multiplies is quick. One that divides is large and slow. So some processors have none, and compute $\frac{1}{a}$ with a few multiplications. The trick comes from calculus: replace a curve by its tangent, see where the tangent meets the axis, and do it again. Each round doubles the number of right digits.

Newton's method for a solution of $f(x) = 0$ goes from $x$ to $x - \frac{f(x)}{f'(x)}$. For $f(x) = \frac{1}{x} - a$ this becomes $x \cdot (2 - a x)$, and the division is gone. Write three functions.

- `newton(f, slope, x, steps)` returns the list of all points from the start `x` on, `steps + 1` in all. `slope` is the derivative of `f`.
- `reciprocal(a, x, steps)` does the same for $\frac{1}{a}$ with the formula above, starting at `x`. It has to work with fractions as well as with floats.
- `quotient(n, d)` returns the whole part of $\frac{n}{d}$ for two positive whole numbers, without any division.

### Example

The square root of 2. Then $\frac{1}{7}$ with fractions, starting at $\frac{1}{10}$, and what is missing to 1 in each step. Then a quotient of two large numbers.

```python
from fractions import Fraction
print(*newton(lambda x: x * x - 2, lambda x: 2 * x, 1.0, 5), sep="\n")
tries = reciprocal(7, Fraction(1, 10), 4)
print(*[1 - 7 * x for x in tries])
print(quotient(10**60, 7**30) == 10**60 // 7**30)
```

```text output
1.0
1.5
1.4166666666666667
1.4142156862745099
1.4142135623746899
1.4142135623730951
3/10 9/100 81/10000 6561/100000000 43046721/10000000000000000
True
```

### Rules

- `slope` is never 0 at the points that are visited.
- In `reciprocal`, `a` and `x` are of the same kind, or whole numbers: with a `Fraction` as start, all results are exact.
- `quotient` may use `+`, `-`, `*`, comparisons, shifts with `<<` and `>>`, and `int.bit_length`. The tests give it whole numbers that refuse `/`, `//`, `%` and `divmod`.
- `n` and `d` can have thousands of digits, and `n` can be smaller than `d`. One call with 10,000 digits takes less than a second. Subtracting `d` again and again takes too long.

### Hints

<details>
<summary>Hint 1: fractions without fractions</summary>

Choose a power $2^k$ larger than $n$, and look for the whole number $x \approx \frac{2^k}{d}$. In the formula, 1 becomes $2^k$. Then $\frac{n}{d} \approx \frac{n x}{2^k}$, and dividing by $2^k$ is a shift.

</details>

<details>
<summary>Hint 2: where to start</summary>

If $d$ has $b$ bits, then $2^{b-1} \le d < 2^b$. So $2^{k-b}$ is at most $\frac{2^k}{d}$ and more than half of it. How many rounds are needed from there?

</details>

<details>
<summary>Hint 3: the last unit</summary>

Shifts cut off digits, so the result can be wrong by a few units. Compute $n - q d$, and correct $q$ until this remainder lies between 0 and $d - 1$.

</details>

## Theory

### The tangent

Near a point $x$, a curve is close to its tangent: $f(x + h) \approx f(x) + f'(x)\, h$. The right side is 0 for $h = -\frac{f(x)}{f'(x)}$. That is the step of Newton. For $f(x) = \frac{1}{x} - a$ one has $f'(x) = -\frac{1}{x^2}$, and

$$x - \frac{\frac{1}{x} - a}{-\frac{1}{x^2}} = x + x^2 \left(\frac{1}{x} - a\right) = x\,(2 - a x)$$

### Why the digits double

Let $r = 1 - a x$ be what is missing: the *relative error* of $x$ as a value for $\frac{1}{a}$. After one step,

$$1 - a \cdot x(2 - ax) = 1 - 2ax + (ax)^2 = (1 - ax)^2 = r^2$$

This is exact, without any approximation. An error of $10^{-3}$ becomes $10^{-6}$, then $10^{-12}$. And one sees at once where one may start: the method converges if and only if $|r| < 1$, so for $0 < x < \frac{2}{a}$ with a positive $a$. From $r \le \frac{1}{2}$, after $j$ steps the error is at most $2^{-2^j}$. For 64 bits six steps are enough, for a million bits twenty.

For other functions the same happens near a solution, with a factor: the new error is about $\frac{f''(x)}{2 f'(x)}$ times the square of the old one. The reason is that the tangent misses the curve by the term with $h^2$.

## Explanation

In the example, 7 times the tries misses 1 by $\frac{3}{10}$, then by $\frac{9}{100}$, then by $\frac{81}{10{,}000}$: each time the square of the number before.

`quotient` computes with whole numbers, scaled by $2^k$. The start is off by less than a half, and the loop runs until nothing changes any more or the error is below one unit. Cutting off the last digits in a shift does no lasting harm, because each step corrects the errors of the last one. At the end the remainder tells whether $q$ is right, and it is moved by a few units if not.

Libraries for very large numbers divide in this manner too, since [fast methods for multiplication](wave-fast-fourier) are known. In a processor, the first digits come from a small table, and two or three rounds do the rest.

## Afterwards

<details>
<summary>What does one step of Newton's method do?</summary>

It replaces the curve by its tangent at the current point and goes to the place where the tangent meets the axis: x − f(x)/f′(x).

</details>

<details>
<summary>How fast does Newton's method converge near a simple solution?</summary>

The error is squared in each step, up to a constant factor. So the number of right digits doubles.

</details>

<details>
<summary>For which starting values does x ↦ x(2 − ax) lead to 1/a, for a positive a?</summary>

For 0 < x < 2/a. The quantity 1 − ax is squared in each step, so it has to be between −1 and 1.

</details>
