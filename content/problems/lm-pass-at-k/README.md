---
name: lm-pass-at-k
title: Solved within ten attempts?
tags: [evaluation, probability, code]
difficulty: Intermediate
---

## Statement

Programs that a model writes can be run against tests. So one lets it try several times, and asks how likely it is that at least one of $k$ attempts passes. This number is called *pass@k*, and nearly every report on models that write code gives it.

If each attempt is right with the probability $p$, the answer is $1 - (1 - p)^k$. But nobody knows $p$. One has $n$ attempts, of which $c$ passed. Putting $c / n$ in the place of $p$ looks natural, and it is wrong on average: it gives too little. The right way is to ask: if one picks $k$ of these $n$ attempts at random, how likely is it that at least one of them passed?

- `pass_at_k(n, c, k)` returns exactly this probability, as a `float`.
- `average(estimate, p, n, k)` checks such an estimate. An experiment with $n$ attempts gives $c$ right ones with the probability $\binom{n}{c} p^c (1 - p)^{n - c}$. Return the mean of `estimate(n, c, k)` over all possible $c$ from 0 to $n$, weighted with it. If the estimate is a good one, this is $1 - (1 - p)^k$.

### Example

A hard task: one attempt in twenty is right. With 20 attempts, the natural estimate for pass@10 is too low by 6 points on average, and the right one is exact.

```python
def plug_in(n, c, k):
    return 1 - (1 - c / n) ** k

p, n, k = 0.05, 20, 10
print(f"truth      {1 - (1 - p) ** k:.3f}")
for estimate in (plug_in, pass_at_k):
    print(f"{estimate.__name__:9}  {average(estimate, p, n, k):.3f}")
```

```text output
truth      0.401
plug_in    0.336
pass_at_k  0.401
```

### Rules

- $0 \le c \le n$ and $1 \le k \le n$.
- $n$ can be a few thousand. No number may overflow.
- `p` lies between 0 and 1, and both ends are possible.
- `estimate` takes `(n, c, k)` and returns a number.

### Hints

<details>
<summary>Hint 1: count the bad cases</summary>

In how many ways can one pick $k$ of the $n$ attempts? In how many of them have all $k$ failed? `math.comb(a, b)` counts, and it returns 0 if $b$ is larger than $a$.

</details>

<details>
<summary>Hint 2: large numbers</summary>

`math.comb` gives whole numbers of any size, and Python can divide two of them exactly enough, even if neither fits into a float. For the average, `math.comb` times a tiny power is a problem: a huge whole number cannot be turned into a float. What about logarithms? `math.lgamma(n + 1)` is $\ln n!$.

</details>

## Theory

### Why the natural estimate is too low

The curve $1 - (1 - p)^k$ rises quickly at first and then flattens. If $c / n$ is a little above $p$, the estimate gains little. If it is as much below, it loses more. So the errors do not cancel, and on average it comes out too low. This holds for every curve that bends downwards, and is known as *Jensen's inequality*. More attempts make the error smaller, but it does not go away.

### Why picking is exact

Think of $k$ attempts out of $n$, chosen without looking. They are $k$ independent attempts of the model like any others. So at least one of them passes with the probability $1 - (1 - p)^k$. The function computes this probability for each result $c$, and the average over all results is the truth, for every $p$ and every $n \ge k$. An estimate with this property is called *unbiased*.

## Explanation

The formula is

$$1 - \binom{n - c}{k} \bigg/ \binom{n}{k}$$

If fewer than $k$ attempts failed, every choice contains a right one, and the result is 1. `math.comb` returns 0 there, so no special case is needed.

For a benchmark, one takes the mean over all tasks. With $n = k$, the estimate for a task can only be 0 or 1. With $n$ much larger, the result is steadier: papers often use 200 attempts for pass@100.

One should also ask what pass@k is good for. In practice, somebody has to pick the right one of the $k$ programs, and without tests, that is the hard part.

## Afterwards

<details>
<summary>What does pass@k mean?</summary>

The probability that at least one of k attempts at a task passes its tests, as a mean over all tasks.

</details>

<details>
<summary>Why is 1 - (1 - c/n)^k no good estimate for it?</summary>

The curve bends downwards, so errors in c/n do not cancel. It is too low on average. Counting the choices of k from the n attempts is exact.

</details>
