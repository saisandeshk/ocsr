---
name: math-telescoping-series
title: A sum in which almost everything cancels
tags: [math, series, exact-arithmetic]
difficulty: Intermediate
---

## Statement

Some long sums fold up like a telescope: each term takes away what another one has added, and only the two ends are left. A classic is $\frac{1}{1 \cdot 3} + \frac{1}{2 \cdot 4} + \frac{1}{3 \cdot 5} + \dots$ Its terms do not look like differences, but they are:

$$\frac{1}{k(k+d)} = \frac{1}{d}\left(\frac{1}{k} - \frac{1}{k+d}\right)$$

Write two functions.

`telescoped(b, lag, n)` returns $\sum_{k=1}^{n} \big(b(k) - b(k + d)\big)$, where $d$ is `lag`. `b` is a function of a whole number. It is called only for the two ends that survive.

`gap_sum(n, lag)` returns $\sum_{k=1}^{n} \frac{1}{k(k+d)}$ as an exact `Fraction`, with the help of the first one.

### Example

The sum above, with a lag of 2. Four terms can be checked by hand: $\frac{1}{3} + \frac{1}{8} + \frac{1}{15} + \frac{1}{24} = \frac{17}{30}$. A thousand billion terms take no longer, and they show where the sum is going.

```python
print(gap_sum(4, 2))
print(gap_sum(1000, 2))
print(float(gap_sum(10**12, 2)))
```

```text output
17/30
375625/501501
0.749999999999
```

### Rules

- `lag` is at least 1, and `n` at least 0. A sum of no terms is 0.
- `telescoped` calls `b` at most `2 * lag` times, whatever `n` is, and also with an `n` smaller than `lag` it is right.
- `telescoped` only adds and subtracts what `b` gives, so fractions stay fractions.

### Hints

<details>
<summary>Hint 1: write the first terms out</summary>

Take a lag of 2 and write down $b(1) - b(3) + b(2) - b(4) + b(3) - b(5) + \dots$ up to $n = 5$. Cross out what cancels. How many of the added ones are left, and how many of the subtracted ones?

</details>

<details>
<summary>Hint 2: in general</summary>

The sum adds $b$ at the places $1$ to $n$ and subtracts it at the places $1 + d$ to $n + d$. Which places are in only one of the two ranges?

</details>

<details>
<summary>Hint 3: a short sum</summary>

If $n$ is smaller than the lag, the two ranges do not meet, and nothing cancels. Try $n = 2$ with a lag of 5: does your formula with the two ends still give the right sum?

</details>

## Theory

### Two ranges, one shifted

$$\sum_{k=1}^{n} b(k) - \sum_{k=1+d}^{n+d} b(k)$$

The places from $1 + d$ to $n$ are in both sums and cancel. What remains is the beginning of the first one, $b(1)$ to $b(d)$, and the end of the second one, $b(n+1)$ to $b(n+d)$.

If $n$ is smaller than $d$, the two ends overlap: the places from $n+1$ to $d$ are in both. They are added and subtracted, so the formula holds as it is.

### And without an end

If $b(k)$ goes to 0, so does the second part, since it always has $d$ terms. The infinite sum is then $b(1) + \dots + b(d)$. For the example this gives

$$\sum_{k=1}^{\infty} \frac{1}{k(k+2)} = \frac{1}{2}\left(1 + \frac{1}{2}\right) = \frac{3}{4}$$

For most infinite sums there is no such formula. Whoever finds a telescope in one is lucky.

## Explanation

Remembering only $b(1) - b(n+1)$ is the usual mistake. It is right for a lag of 1. With a lag of $d$, there are $d$ telescopes, one inside the other, and each leaves two ends.

`Fraction` keeps the result exact. It costs little here, since only a few fractions are added. Adding a thousand different ones would give a denominator with hundreds of digits on the way.

The same cancellation is behind running sums: the sum of `x[i:j]` is the difference of two prefix sums, however long the piece is. And it is the reason why an integral needs only the values of an antiderivative at the two ends.

## Afterwards

<details>
<summary>What is left of $\sum_{k=1}^{n} (b(k) - b(k+1))$?</summary>

$b(1) - b(n+1)$. Everything between is added once and subtracted once.

</details>

<details>
<summary>How do you turn $\frac{1}{k(k+1)}$ into a difference?</summary>

$\frac{1}{k} - \frac{1}{k+1}$.

</details>

<details>
<summary>How many terms survive if $b(k+3)$ is subtracted from $b(k)$?</summary>

Six: the first three that are added and the last three that are subtracted.

</details>
