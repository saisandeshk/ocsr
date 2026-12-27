---
name: math-combinatorics
title: How soon do two people share a birthday?
tags: [math, combinatorics, probability]
difficulty: Beginner
---

## Statement

Every record in a database gets a random number out of a million as its id. How many records can there be before two of them probably have the same id? Most people guess hundreds of thousands. It is a little more than a thousand. The same question about 365 birthdays has the famous answer 23.

The way to it is to count the lists of $k$ values in two ways: those in which no value occurs twice, and all of them. If all lists are equally likely, the quotient is the chance that there is no pair.

Write two functions.

`all_different(n, k)` returns the probability that $k$ random values out of $n$ are all different, as a `float`. Every value is drawn from all $n$, so it can come again.

`how_many(n, chance)` returns the smallest $k$ for which the chance of at least one pair is `chance` or more, as an `int`.

### Example

With 23 people, a pair is a little more likely than not. For ids out of a million, 1178 are enough, and 142 already bring a risk of 1%.

```python
print(round(1 - all_different(365, 22), 4), round(1 - all_different(365, 23), 4))
print(how_many(365, 0.5))
print(how_many(1_000_000, 0.5), round(1 - all_different(1_000_000, 142), 4))
```

```text output
0.4757 0.5073
23
1178 0.01
```

### Rules

- A list with 0 or 1 values has no pair. If $k > n$, there is a pair for certain.
- `chance` is above 0 and at most 0.99.
- `all_different` has to work for $n = 10^6$ and $k = 2000$, where the two counts are too large for floats.
- `n` is up to $10^6$. The tests call `how_many` with such an `n` several times, so it has to take a number of steps that is close to its answer.

### Hints

<details>
<summary>Hint 1: the two counts</summary>

How many choices does the first value have, the second, the third, if none may come twice? And if any may come?

</details>

<details>
<summary>Hint 2: no large numbers</summary>

Both counts have $k$ factors. Pair them up and multiply the $k$ quotients.

</details>

<details>
<summary>Hint 3: the smallest number</summary>

When one more person comes in, the chance of no pair is multiplied by one more factor. You need not begin again for each $k$.

</details>

## Theory

### With order, with and without repetition

There are $n$ choices for each of $k$ places, so $n^k$ lists. If no value may come twice, the choices get fewer: $n (n-1) \cdots (n-k+1)$, which is $\frac{n!}{(n-k)!}$. So

$$P(\text{no pair}) = \frac{n}{n} \cdot \frac{n-1}{n} \cdot \frac{n-2}{n} \cdots \frac{n-k+1}{n}$$

Factor $i$ is the chance that person $i$ misses all the birthdays before.

Why not count sets, where the order does not matter? Because they are not equally likely. The days $\{3, 5\}$ come up in two ways and $\{3, 3\}$ in one.

### Where the square root comes from

For a small $x$, $1 - x \approx e^{-x}$. The product becomes a sum in the exponent, $0 + 1 + \dots + (k-1) = \frac{k(k-1)}{2}$:

$$P(\text{no pair}) \approx e^{-k(k-1)/(2n)}$$

$\frac{k(k-1)}{2}$ is the number of pairs of people. Each pair has the chance $\frac{1}{n}$ to match. That is why 23 people are enough: they form 253 pairs. The chance reaches one half at about $k = 1.18 \sqrt{n}$.

## Explanation

The surprise comes from thinking of *my* birthday. That somebody has the same birthday as I do becomes likely only with 253 people. Here, any two may match.

This decides how long random ids have to be. With 32 bits, there are 4.3 billion ids, and a collision becomes likely at about 77,000. With the 122 random bits of a UUID, one would need $2.7 \cdot 10^{18}$ of them. A hash function with 256 bits is called 128 bits strong against collisions, for the same reason.

Real birthdays are not spread evenly. This makes pairs a little more likely, never less.

For huge $n$, one takes the formula with the exponent, since $k$ steps are too many.

## Afterwards

<details>
<summary>In how many ways can $k$ places be filled with $n$ things, with and without repetition?</summary>

$n^k$ with repetition, and $n (n-1) \cdots (n-k+1)$ without.

</details>

<details>
<summary>How many random ids out of $n$ can one give out until a collision is as likely as not?</summary>

About $1.18 \sqrt{n}$.

</details>

<details>
<summary>Why are 23 people enough for a common birthday?</summary>

They form 253 pairs, and each pair matches with the chance 1/365.

</details>
