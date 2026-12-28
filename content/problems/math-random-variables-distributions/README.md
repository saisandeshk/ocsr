---
name: math-random-variables-distributions
title: Dice games, in exact fractions
tags: [math, probability, distributions]
difficulty: Beginner
---

## Statement

One player throws two dice and takes the better one, the other throws one, and a tie goes to the second player. Is that fair? One could play a million rounds. But one can also know it exactly, since every number that comes from a throw of dice has a *distribution*: a list of its values, with the probability of each.

If $X$ and $Y$ are independent, then $f(X, Y)$ is a random number as well, for any function $f$, such as the sum or the larger of the two. Its distribution follows from the other two:

$$P\big(f(X, Y) = z\big) = \sum_{f(x, y) = z} P(X = x)\, P(Y = y)$$

Write two functions. A distribution is a `dict` from each value to its probability.

`combine(X, Y, f)` returns the distribution of `f(x, y)`, if `X` and `Y` are independent.

`chance(X, event)` returns the probability that `event(x)` is true.

### Example

The game above. The first player wins 125 of 216 rounds.

```python
from fractions import Fraction

die = {n: Fraction(1, 6) for n in range(1, 7)}
two = combine(die, die, lambda a, b: a + b)
print(two[7], chance(two, lambda n: n >= 10))
better = combine(die, die, max)
lead = combine(better, die, lambda a, b: a - b)
print(chance(lead, lambda n: n > 0))
```

```text output
1/6 1/6
125/216
```

### Rules

- Probabilities may be `Fraction` or `float`. With fractions, the result is exact. The order of the values plays no part.
- Values are whatever can be a key of a `dict`: numbers, texts or pairs.
- Each value occurs once in the result, with all that leads to it added up. A value that nothing leads to is not in it.
- If no value fits the event, the chance is 0.
- `X` and `Y` are not changed.

### Hints

<details>
<summary>Hint 1: all pairs</summary>

Two dice can fall in 36 ways. For each way, which value comes out, and how likely is this way?

</details>

<details>
<summary>Hint 2: the same value again</summary>

A sum of 7 comes about in six ways. What do you do if the value is in the result already?

</details>

## Theory

### What a random variable is

A throw has an outcome, such as (3, 5). A *random variable* turns each outcome into a value: the sum 8, the larger number 5, the difference $-2$. All these belong to the same throw. The distribution of such a value collects the probabilities of all outcomes that lead to it.

That is why `combine` can be used on its own results. The sum of two dice is a value with a distribution, and one can add a third die to it in the same way. Three calls give the sum of four dice, with 1296 outcomes, from tables with at most 24 values.

### From one coin to the binomial distribution

Let a coin give 1 with the probability $p$ and 0 otherwise. The sum of $n$ throws has the value $k$ in as many ways as one can [choose](math-factorial-and-binomial-coefficient) the $k$ throws that give 1, and each way has the probability $p^k (1-p)^{n-k}$:

$$P(k) = \binom{n}{k}\, p^k (1-p)^{n-k}$$

Adding coin after coin with `combine` gives the same numbers, without a formula. It still works if each coin has a $p$ of its own, for which there is no such formula.

## Explanation

`lead` is made of `better` and a *new* die. Combining `better` with one of its own two dice would be wrong, since they are not independent: the better one is never less than either of them. `combine` cannot notice this. It gets two tables and multiplies.

For sums of whole numbers, the calculation is a convolution, and `np.convolve` does it on two arrays of probabilities. The version with a `dict` works for any function and any values.

With floats, `0.1 + 0.2` and `0.3` are two different keys. If values are not whole numbers, count in cents.

If a value has a million possible outcomes, exact tables get too large. Then one does play a million rounds, and gets [an answer with an error](data-science-monte-carlo-estimation).

## Afterwards

<details>
<summary>What is the distribution of a random variable?</summary>

The list of its values with their probabilities. They add up to 1.

</details>

<details>
<summary>$X$ and $Y$ are independent. How likely is $X + Y = z$?</summary>

Go through all pairs with $x + y = z$, and add up the products of their probabilities.

</details>

<details>
<summary>Why is a sum of 7 more likely with two dice than a sum of 12?</summary>

Six of the 36 outcomes lead to 7, and only one to 12.

</details>
