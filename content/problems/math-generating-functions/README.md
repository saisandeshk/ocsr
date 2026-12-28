---
name: math-generating-functions
title: In how many ways can you pay one euro?
tags: [math, combinatorics, polynomials]
difficulty: Intermediate
---

## Statement

In how many ways can you pay 10 cents with coins of 1, 2 and 5? One can list them, and will miss one. There is a trick that turns the question into a multiplication. Let the *exponent* of $x$ stand for an amount. All ways to use coins of 2 are then

$$1 + x^2 + x^4 + x^6 + \dots$$

for none, one, two, three of them. If you multiply such sums for all coins, the exponents add up, as the amounts do. Each way of paying gives one term. So the number of ways to pay 10 is the number in front of $x^{10}$. A sum that is used like this, only as a row of numbers, is a *generating function*.

Write two functions. A sum is a list: entry $k$ is the number in front of $x^k$.

`multiply(a, b, top)` returns the product of two such lists, up to and including $x^{\text{top}}$, as a list of the length `top + 1`.

`ways(amount, coins)` returns the number of ways to pay `amount` with any number of each of the `coins`.

### Example

$(1 + x)^2 = 1 + 2x + x^2$. Then the ten ways to pay 10 cents, and all ways to pay one euro.

```python
print(multiply([1, 1], [1, 1], 2))
print(multiply([1, 1], [1, 1], 4), multiply([1, 1], [1, 1], 1))
print(ways(10, [1, 2, 5]))
print(ways(100, [1, 2, 5, 10, 20, 50, 100]))
```

```text output
[1, 2, 1]
[1, 2, 1, 0, 0] [1, 2]
10
4563
```

### Rules

- The entries of a list are whole numbers of any size, and all results are exact.
- The lists `a` and `b` may be shorter or longer than `top + 1`. What is missing counts as 0, and what is beyond is ignored.
- The order in which one pays does not matter: 1 + 2 and 2 + 1 are one way.
- The coins are different whole numbers above 0. There is one way to pay 0: with nothing. If an amount cannot be paid, the answer is 0.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: which terms meet?</summary>

$x^3$ in the product comes from $x^0 \cdot x^3$, $x^1 \cdot x^2$, and so on. Which entries of both lists contribute to entry $i + j$?

</details>

<details>
<summary>Hint 2: one coin after the other</summary>

Begin with the list for "no coins at all": only the amount 0 can be paid, in one way. What do you multiply it with for each kind of coin?

</details>

## Theory

### Why multiplying counts

Multiply $(1 + x + x^2 + \dots)(1 + x^2 + x^4 + \dots)(1 + x^5 + x^{10} + \dots)$. To get one term of the product, choose one term from each bracket, for example $x^3 \cdot x^2 \cdot x^5 = x^{10}$. That is three coins of 1, one of 2 and one of 5. Every choice is one way to pay, and every way is one choice. The number in front of $x^{10}$ counts those that end at 10.

$x$ never gets a value here. It keeps the amounts apart, and the rule $x^i x^j = x^{i+j}$ does the adding.

### A closed form

The sum for the coin $c$ is a [geometric series](math-geometric-series), $\frac{1}{1 - x^c}$. So the whole answer to the coin question fits on one line:

$$\frac{1}{(1 - x)(1 - x^2)(1 - x^5)} = 1 + x + 2x^2 + 2x^3 + 3x^4 + 4x^5 + \dots$$

## Explanation

Multiplying with $\frac{1}{1 - x^c}$ can be done with one addition per entry: if $B = \frac{A}{1 - x^c}$, then $B = A + x^c B$, so `b[k] = a[k] + b[k - c]`. That is the well-known program for the coin problem in books about dynamic programming, found here without thinking about coins.

The same trick answers many questions. $(1 + x)^n$ has the [binomial coefficients](math-factorial-and-binomial-coefficient) as entries: each factor says "take it or leave it". The powers of $\frac{1}{6}(x + x^2 + \dots + x^6)$ hold the chances for [sums of dice](math-random-variables-distributions). And $\frac{x}{1 - x - x^2}$ has the Fibonacci numbers.

What `multiply` does is a *convolution*, the operation that also slides [a filter over an image](vision-conv-single-filter). `np.convolve` computes it for floats and 64-bit numbers, and overflows for larger ones.

## Afterwards

<details>
<summary>What does the coefficient of $x^k$ in a generating function count?</summary>

The number of ways to reach the total $k$.

</details>

<details>
<summary>Why do numbers of ways multiply like polynomials?</summary>

Choosing one term from each factor is choosing one part from each kind. The exponents add up, as the amounts do.

</details>

<details>
<summary>Which polynomial has the binomial coefficients $\binom{n}{k}$ as its entries?</summary>

$(1 + x)^n$. Each factor gives the choice to take one thing or to leave it.

</details>
