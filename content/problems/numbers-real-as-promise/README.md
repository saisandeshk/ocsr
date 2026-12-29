---
name: numbers-real-as-promise
title: A real number is a program that gets as close as you ask (exact real arithmetic)
tags: [math, real numbers, functions]
difficulty: Advanced
---

## Statement

Which is larger, $\sqrt{10} + \sqrt{11}$ or $\sqrt{5} + \sqrt{18}$? A calculator answers. For two sums of nine roots each, it says that they are equal, with all of its digits, and it is wrong. No fixed number of digits is enough for all questions. So do not store digits. Store a program that delivers as many as somebody asks for.

Here a real number $x$ is a function that keeps this promise: `x(n)` returns a fraction with

$$|x(n) - x| \le 2^{-n} \qquad \text{for each whole number } n \ge 0$$

This is what mathematicians mean when they build the real numbers from the fractions: a number is given by fractions that come as close to it as you like. Write five functions. Fractions are of the type `Fraction`.

- `rational(q)` returns the real number for the fraction or whole number `q`.
- `root(q)` returns the square root of a fraction or whole number $q \ge 0$ as a real number.
- `add(x, y)` and `times(x, y)` return the sum and the product of two real numbers, as real numbers again.
- `less(x, y)` returns whether $x < y$, for two real numbers that are not equal.

### Example

The sum of two roots to 40 places. Then the two sums of nine roots, once with floats and once with promises.

```python
from math import sqrt
s = add(root(10), root(11))
print(round(s(140) * 10**40))
print(less(s, add(root(5), root(18))))

def total(numbers):
    s = rational(0)
    for k in numbers:
        s = add(s, root(1_000_000 + k))
    return s

a = [1, 25, 31, 84, 87, 134, 158, 182, 198]
b = [2, 18, 42, 66, 113, 116, 169, 175, 199]
print([round(sum(sqrt(1_000_000 + k) for k in ks), 9) for ks in (a, b)])
print(less(total(a), total(b)), less(total(b), total(a)))
```

```text output
64789024505237791811138262811034052176466
False
[9000.449983569, 9000.449983569]
True False
```

### Rules

- Every real number returns a `Fraction`, and keeps its promise for each `n` from 0 on. Any fraction within $2^{-n}$ is right.
- The arguments of `add` and `times` are any functions that keep the promise, not only those that you made. Their values for different `n` may lie on different sides of the number.
- No floats, and no fixed number of digits.
- `less` ends for all numbers that differ, however little. For equal numbers it may run forever, and the tests do not ask for that.
- `times` asks its two numbers for no more than about $\log_2(|x| + |y|) + 5$ digits beyond $n$.

### Hints

<details>
<summary>Hint 1: two errors add up</summary>

If you ask both numbers for a precision of $2^{-n}$, the sum of the answers may be off by twice as much. What do you have to ask for instead?

</details>

<details>
<summary>Hint 2: a root with whole numbers</summary>

`math.isqrt(m)` is the whole part of $\sqrt m$. For which $m$ is $\text{isqrt}(m) / 2^n$ within $2^{-n}$ of $\sqrt q$? Write $q$ as $\frac{a}{b}$ and use `//`.

</details>

<details>
<summary>Hint 3: a product of two wrong numbers</summary>

$xy - x'y' = x(y - y') + y'(x - x')$. If both factors are off by $2^{-m}$, the product is off by $(|x| + |y'|)\, 2^{-m}$. You do not know $x$, but `x(0)` is within 1 of it. How many extra digits do you need?

</details>

## Theory

### Why the sum keeps its promise

$|(x' + y') - (x + y)| \le |x' - x| + |y' - y|$, which is the triangle inequality. With $x' = x(n+1)$ and $y' = y(n+1)$ this is at most $2^{-(n+1)} + 2^{-(n+1)} = 2^{-n}$.

### Why the product keeps its promise

Let $B = |x(0)| + |y(0)| + 3$. Then $|x| \le |x(0)| + 1$ and $|y'| \le |y| + 1 \le |y(0)| + 2$, so $|x| + |y'| \le B$. Choose $k$ with $2^k \ge B$ and ask both for $n + k$. The error is at most $B \cdot 2^{-(n+k)} \le 2^{-n}$.

A large factor makes the error of the other one large. So how much one has to ask for depends on the numbers, and it is found out at run time.

### Why "equal" cannot be decided

If $x < y$, there is an $n$ with $2^{-n} < \frac{y - x}{4}$. From then on, the two answers are more than $2 \cdot 2^{-n}$ apart, and `less` sees which one is smaller. If $x = y$, this never happens. After a million digits that agree, the next one may differ.

That is no weakness of this program. Whoever could decide for every pair of such programs whether they mean the same number could also decide whether any program ever stops, and that is impossible. A real number holds infinitely many digits of information, and every program has seen only finitely many.

## Explanation

A real number here is a function that keeps other functions inside: `add(x, y)` computes nothing. Only when somebody asks for a precision does the question travel down through the whole expression, a little sharper at every step.

Nothing is stored, so in `add(x, x)` everything is computed twice, and long chains of operations become slow. Libraries for exact real numbers remember the best answer so far and ask for more only if it does not suffice.

The two sums of nine roots differ by $3.3 \cdot 10^{-37}$. How close two sums of $k$ roots can come without being equal is not known well enough, and that has consequences: nobody has shown how to decide quickly which of two routes through given points is shorter, when both lengths are sums of roots.

Floats turn it around: a fixed number of digits, always fast, and the error grows unseen. For most purposes that is the better bargain. Programs that prove something with a computer use intervals or promises like these.

## Afterwards

<details>
<summary>In what sense is a real number a sequence of fractions?</summary>

It is given by fractions that come as close to it as one likes, with a known bound for the distance of each.

</details>

<details>
<summary>You want x + y within 2⁻ⁿ. How precisely do you have to know x and y?</summary>

Both within 2⁻⁽ⁿ⁺¹⁾. The errors add up, by the triangle inequality.

</details>

<details>
<summary>Why can a program show that two real numbers differ, and not that they are equal?</summary>

If they differ, a finite precision separates them. If they are equal, each precision leaves the possibility that a later digit differs.

</details>
