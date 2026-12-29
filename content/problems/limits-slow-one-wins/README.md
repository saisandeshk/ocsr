---
name: limits-slow-one-wins
title: The last moment at which the power is ahead (growth without a table)
tags: [limits, growth, exact arithmetic]
difficulty: Intermediate
---

## Statement

$n^{100}$ against $1.01^n$: for $n = 2$ the first is a number with 31 digits, and the second is 1.02. For $n = 1000$ it is $10^{300}$ against 20,959. Whoever believes in tables gives up here. But the theorem says that exponential growth beats every power in the end. You find the last $n$ at which the power is still ahead.

Write two functions, for a whole number $k \ge 1$ and a number $b > 1$.

- `ahead(k, b, n)` returns whether $n^k \ge b^n$, for a whole number $n \ge 1$. The answer has to be exact.
- `last_lead(k, b)` returns the largest whole number $n \ge 1$ with $n^k \ge b^n$, or 0 if there is none.

### Example

For $n^2$ against $2^n$ there is a tie at 4, and this counts as ahead. The last line is the contest from above.

```python
from fractions import Fraction
print([ahead(2, 2, n) for n in range(1, 8)])
print(last_lead(2, 2), last_lead(10, 2), last_lead(1, 3))
print(last_lead(100, Fraction(101, 100)))
```

```text output
[False, True, True, True, False, False, False]
4 58 0
117308
```

### Rules

- $k$ is at most 200. $b$ is an `int` or a `Fraction`, and at least 1.01.
- Results are exact, also for a tie. Logarithms with floats may help you to find the place, but they may not decide.
- `last_lead` needs less than two seconds. The answers go up to about 250,000, so do not compare for every $n$.

### Hints

<details>
<summary>Hint 1: a comparison without fractions</summary>

If $b = \frac pq$, you compare $n^k$ with $\frac{p^n}{q^n}$. How do you get rid of the division? Python's whole numbers have as many digits as they need.

</details>

<details>
<summary>Hint 2: who is ahead, and when</summary>

Take logarithms: $k \log n$ against $n \log b$. Draw both as functions of $n$. One is a straight line, and the other is bent downward. How often can they meet?

</details>

<details>
<summary>Hint 3: where to look</summary>

The lead of the power is largest where the two curves have the same slope. Is the power ahead there? If yes, the last lead is somewhere on the right of it, and you can halve the interval.

</details>

## Theory

### Why the exponential function wins

Going from $n$ to $n + 1$ multiplies $b^n$ by $b$, always. It multiplies $n^k$ by $\left(1 + \frac1n\right)^k$, and this factor tends to 1. Once it is below $b$, the exponential function catches up in each step by a factor that only gets better. For $n^{100}$ and $1.01^n$ this begins at $n \approx 10{,}050$. From there on, the lead melts, and from $n = 117{,}309$ on it is gone.

One line proves the limit. For $b = 1 + c$ and $n > 2k$, take a single term of the binomial theorem:

$$b^n = (1 + c)^n \ge \binom{n}{k+1} c^{k+1} \ge \left(\frac{n}{2}\right)^{k+1} \frac{c^{k+1}}{(k+1)!}$$

because each of the $k + 1$ factors $n, n - 1, \dots, n - k$ is at least $\frac n2$. This is a constant times $n^{k+1}$, and so $\frac{n^k}{b^n}$ is at most a constant divided by $n$.

### Where the last lead is

Let $g(x) = k \log x - x \log b$. The power is ahead where $g(x) \ge 0$. The slope $g'(x) = \frac kx - \log b$ falls all the time, and is 0 at the top $x_0 = \frac{k}{\log b}$. So $g$ rises up to $x_0$ and falls after it. The places where $g \ge 0$ form a single interval around $x_0$, or there are none. If the interval contains a whole number at all, it contains $\lfloor x_0 \rfloor$ or $\lfloor x_0 \rfloor + 1$. And from there, "ahead" changes to "behind" exactly once.

## Explanation

The search doubles a step until the power is behind, and then halves the interval. Each question is answered with whole numbers. Near 117,308, $101^n$ has some 235,000 digits, and still only about 30 such numbers are needed.

Could one use only floats? $g(n)$ is a difference of two numbers of the size 1000, so it is known up to about $10^{-13}$. That is mostly enough, but a tie such as $256^{32} = 2^{256}$ needs an exact 0. With floats one does not know which side the rounding is on.

The same happens one floor below: $(\log n)^k$ against $n$. With $n = 2^m$ this is $m^k$ against $2^m$, the same contest again. So $n$ beats every power of its logarithm. In the theory of algorithms, this is why $n \log^5 n$ is written off as "nearly linear", and why it can still be slower than $n^2$ for every $n$ that fits into a computer.

## Afterwards

<details>
<summary>Which one is larger in the end, n¹⁰⁰ or 1.01ⁿ?</summary>

The exponential one, from n = 117,309 on.

</details>

<details>
<summary>Why does exponential growth beat every power?</summary>

From n to n + 1 it grows by the fixed factor b. The power grows by (1 + 1/n)ᵏ, and this factor tends to 1.

</details>

<details>
<summary>What does this say about (log n)⁵ and n?</summary>

With n = 2ᵐ it is the same contest, m⁵ against 2ᵐ. So n wins.

</details>
