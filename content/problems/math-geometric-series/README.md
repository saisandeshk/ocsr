---
name: math-geometric-series
title: What stays in the body
tags: [math, series, geometric-series]
difficulty: Beginner
---

## Statement

Somebody takes the same dose of a medicine every day. Until the next day, the body gets rid of a part of what is in it, and a share $r$ is kept. Right after the third dose $a$, there are three doses of different ages:

$$a + a r + a r^2$$

Each term is the one before times $r$. That is a *geometric series*, and it answers what one wants to know: does the level grow forever, where does it end, and when is it nearly there?

Write three functions.

- `level_after(dose, kept, days)`: the level right after the dose of day number `days`. The sum has that many terms.
- `highest_level(dose, kept)`: the level that it comes closer and closer to, the sum of infinitely many terms.
- `days_until(kept, share)`: the first day on which the level reaches this `share` of the highest level, as an `int`.

### Example

100 mg a day, of which 60% are kept until the next day. The level goes to 250 mg, and on the sixth day it has reached 95% of that.

```python
for days in (1, 2, 3, 10):
    print(days, round(level_after(100, 0.6, days), 2))
print(round(highest_level(100, 0.6), 2), days_until(0.6, 0.95))
```

```text output
1 100.0
2 160.0
3 196.0
10 248.49
250.0 6
```

### Rules

- `kept` is at least 0. After 0 days the level is 0.
- If `kept` is 1, nothing is ever lost, and `level_after` is `dose * days`.
- For a `kept` of 1 or more, `highest_level` raises a `ValueError`: the level grows beyond every number. `days_until` is only called with a `kept` below 1.
- `share` lies between 0 and 1, both excluded. It counts as reached if less than `1e-9` is missing. The first day is 1.
- Use no loop over the days: the formula takes as long for a million days as for two.

### Hints

<details>
<summary>Hint 1: one day later</summary>

Multiply the whole sum by $r$ and write it below the sum itself. Which terms stand in both lines? Subtract.

</details>

<details>
<summary>Hint 2: what the dose has to do with it</summary>

Divide the level after $n$ days by the highest level. What is left of $a$? Then ask from which $n$ on this quotient is large enough. The unknown stands in an exponent.

</details>

## Theory

### The sum without adding

Let $S = a + ar + \dots + ar^{n-1}$. Then $rS = ar + \dots + ar^{n}$ has the same terms, except for the two ends. So $S - rS = a - ar^n$, and

$$S = a\, \frac{1 - r^n}{1 - r}, \qquad r \ne 1$$

If $r$ is below 1, then $r^n$ goes to 0, and $\frac{a}{1-r}$ is left. If $r$ is 1 or more, the terms do not become smaller and the sum has no limit.

### When it is nearly there

The share that is reached after $n$ days is $1 - r^n$. The dose has dropped out. Twice the dose leads to twice the level, after the same number of days. Only what the body keeps decides how long it takes:

$$1 - r^n \ge s \quad\Longleftrightarrow\quad n \ge \frac{\log(1 - s)}{\log r}$$

The sign turns around because $\log r$ is negative.

## Explanation

For a share $r = 1$, the formula divides 0 by 0, so this case has a line of its own.

`math.ceil` rounds up to the next whole day. With floats, a quotient that should be exactly 2 can come out a hair above it and give 3. The tolerance in the rules takes care of that.

The same three questions come up wherever something is kept in part. A running mean with a momentum of 0.9 has seen 65% of its final weight after 10 steps and 99% after 44. In reinforcement learning, a reward of 1 at every step with a discount of 0.99 adds up to 100, which is why people say that such an agent looks a hundred steps ahead.

A doctor who needs a high level at once gives a larger first dose. The formula shows why: with equal doses there is no way to be faster.

## Afterwards

<details>
<summary>When does a geometric series have a finite sum, and what is it?</summary>

When the ratio $r$ lies between $-1$ and 1. The sum is $a / (1 - r)$.

</details>

<details>
<summary>Somebody doubles the daily dose. How does this change the final level and the days until it is nearly reached?</summary>

The level doubles. The number of days stays the same, since it depends only on what is kept.

</details>

<details>
<summary>A reward of 1 at every step is discounted with 0.99. What is it worth in total?</summary>

$1 / (1 - 0.99) = 100$.

</details>
