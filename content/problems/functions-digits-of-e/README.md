---
name: functions-digits-of-e
title: A thousand digits of e, and every one of them is certain
tags: [exponential function, series, exact arithmetic]
difficulty: Intermediate
---

## Statement

Put 1 into an account that pays 100% a year. With interest once a year you have 2 in the end, with interest every month 2.613, and every second 2.71828. The limit is $e$. But this is a slow way to find it: a million payments give six digits. There is a sum that finds about a thousand digits with 450 terms, and says how many of them are right:

$$e = 1 + \frac{1}{1!} + \frac{1}{2!} + \frac{1}{3!} + \dots$$

Write two functions.

- `between(n)` returns two fractions `(low, high)` with $\text{low} < e < \text{high}$. `low` is the sum up to the term $\frac{1}{n!}$, and the two differ by at most $\frac{1}{n \cdot n!}$.
- `digits(n)` returns $e$ with `n` digits after the point, cut off and not rounded, as a string such as `"2.718"`.

### Example

The slow way, with a million payments of interest, for comparison.

```python
print(*between(3), *between(5))
low, high = between(10)
print(float(low), float(high))
print((1 + 1 / 1_000_000) ** 1_000_000)
print(digits(50))
```

```text output
8/3 49/18 163/60 1631/600
2.7182818011463845 2.7182818287037036
2.7182804690957534
2.71828182845904523536028747135266249775724709369995
```

### Rules

- `between` is called with $n \ge 1$ and returns two `Fraction`s.
- `digits` is called with $n$ from 1 to 2000 and needs less than a second. Every digit has to be right.
- No floats, no `decimal`, and no stored digits. `math.factorial` is allowed.

### Hints

<details>
<summary>Hint 1: what is missing after the last term?</summary>

The rest is $\frac{1}{(n+1)!} + \frac{1}{(n+2)!} + \dots$. Take out the factor $\frac{1}{(n+1)!}$. Each term in the brackets is at most $\frac{1}{n+1}$ times the one before. Which sum with a known value is larger?

</details>

<details>
<summary>Hint 2: when are the digits certain?</summary>

`low` and `high` are both known. If both begin with the same digits, what about $e$, which lies between?

</details>

<details>
<summary>Hint 3: faster than with fractions</summary>

`Fraction` divides by common factors again and again. You can do without it: from the inside out, the sum up to $\frac{1}{n!}$ is a single fraction with the bottom $n!$. How do top and bottom change when one more term is added?

</details>

## Theory

### How much is missing

Stop after $\frac{1}{n!}$. The rest is

$$\frac{1}{(n+1)!}\left(1 + \frac{1}{n+2} + \frac{1}{(n+2)(n+3)} + \dots\right) < \frac{1}{(n+1)!}\left(1 + \frac{1}{n+1} + \frac{1}{(n+1)^2} + \dots\right)$$

The brackets on the right are a geometric series with the sum $\frac{n+1}{n}$. So the rest is less than

$$\frac{1}{(n+1)!} \cdot \frac{n+1}{n} = \frac{1}{n \cdot n!}$$

and it is larger than 0. This gives `high`. The two bounds share about $\log_{10}(n \cdot n!)$ digits, and for $n = 450$ these are about 1000.

### Why the sum is the limit

By the binomial theorem, $\left(1 + \frac1m\right)^m$ is a sum of terms

$$\binom mk \frac{1}{m^k} = \frac{1}{k!} \cdot \frac{m}{m} \cdot \frac{m-1}{m} \cdots \frac{m-k+1}{m}$$

For large $m$, each of the fractions behind $\frac{1}{k!}$ tends to 1, and what remains is $\frac{1}{k!}$.

### e is no fraction

Suppose that $e = \frac pq$ with $q \ge 1$. Then $q!\,e$ is a whole number, and so is $q!$ times the sum up to $\frac{1}{q!}$. Their difference would be a whole number too. But it is $q!$ times the rest, larger than 0 and less than $\frac1q$. There is no whole number in between.

## Explanation

`digits` adds terms until `low` and `high` give the same digits. This is a proof: $e$ lies between the two, so it must begin with the same digits. It could happen that a long run of nines or zeros stands exactly at the end. Then the loop goes on for a while, and still finds the right digits.

The sum is kept as top and bottom, both whole numbers. One more term $\frac{1}{n!}$ makes $\frac{t}{(n-1)!}$ into $\frac{t \cdot n + 1}{n!}$. The digits then need only one division of large numbers.

The slow way loses because its error is about $\frac{e}{2m}$ for $m$ payments. For one digit more, one needs ten times as many. In the sum, term number 450 is 90 million times smaller than term number 447.

Similar sums, cut into halves again and again so that small numbers are multiplied first, are used for the records. More than thirty trillion digits of $e$ are known.

## Afterwards

<details>
<summary>What is e, as a sum?</summary>

1 + 1/1! + 1/2! + 1/3! + …

</details>

<details>
<summary>How much is missing if the sum for e is stopped after 1/n!?</summary>

More than 0 and less than 1/(n · n!).

</details>

<details>
<summary>What does an account with 100% interest a year have to do with e?</summary>

If the interest is paid in m equal parts during the year, 1 becomes (1 + 1/m)ᵐ, and this tends to e.

</details>
