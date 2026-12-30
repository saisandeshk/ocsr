---
name: data-science-importance-sampling
title: Counting what hardly ever happens
tags: [math, probability, simulation]
difficulty: Advanced
---

## Statement

A dam breaks if the water rises more than 5 standard deviations above normal. How likely is it? Simulate a million years, and most of the time none of them has such a flood. The answer "0 in a million" is no answer. The way out is to simulate a world in which floods are common, and to correct for it.

Draw $x_n$ from another distribution $q$, one that often visits the interesting region. Each result then counts with the weight $w_n = p(x_n) / q(x_n)$: how much more often it comes up in the real world than in the simulated one.

$$E_p[f] \approx \frac{1}{N} \sum_{n=1}^{N} w_n f(x_n), \qquad w_n = \frac{p(x_n)}{q(x_n)}$$

If a few weights are huge, those few results decide everything. The *effective* number of results tells how many equally weighted ones they are worth:

$$N_{\text{eff}} = \frac{(\sum_n w_n)^2}{\sum_n w_n^2}$$

Write two functions. `log_p` and `log_q` are $(N,)$: the logarithms of both densities at the drawn points.

`importance_mean(values, log_p, log_q)` returns the pair of the estimate and its standard error, both `float`. `values` is $(N,)$ and holds the $f(x_n)$. The standard error is the standard deviation of the $w_n f(x_n)$, with $N - 1$, divided by $\sqrt{N}$.

`effective_number(log_p, log_q)` returns $N_{\text{eff}}$ as a `float`.

### Example

The chance of a value above 5 is $2.87 \cdot 10^{-7}$. Drawn around 5 instead of 0, ten thousand points find it within a few percent. In the normal world, none of them comes even close.

```python
rng = np.random.default_rng(0)
print((rng.normal(size=10_000) > 5).sum())
x = rng.normal(5, 1, size=10_000)
log_p, log_q = -(x**2) / 2, -((x - 5) ** 2) / 2
m, off = importance_mean(x > 5, log_p, log_q)
print(f"{m:.3g} give or take {off:.1g}")
print(round(effective_number(np.zeros(4), np.log([1, 1, 1, 1000]))))
```

```text output
0
2.81e-07 give or take 7e-09
3
```

### Rules

- $N \ge 2$. `values` may be `True` and `False`.
- For `effective_number`, a constant that is added to `log_p` or `log_q` changes nothing, even one of 1000 or $-1000$. This happens if a density is known only up to a factor. The logarithms of the weights may also lie 1000 apart from each other.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: from logarithms to a weight</summary>

What does a quotient become in logarithms? When do you go back, before or after subtracting?

</details>

<details>
<summary>Hint 2: a constant of 1000</summary>

$e^{1000}$ is too large for a float. But if all weights are divided by the largest one, $N_{\text{eff}}$ stays as it is. What does this mean for the logarithms?

</details>

## Theory

### Why the weights repair the mean

$$E_p[f] = \int f(x)\, p(x)\, dx = \int f(x)\, \frac{p(x)}{q(x)}\, q(x)\, dx = E_q[w f]$$

One has multiplied and divided by the same thing. The only condition: $q$ must not be 0 where $f p$ is not. A region that is never visited cannot be corrected.

### Which world is the best one?

The error depends on how much $w f$ varies. If $q$ were proportional to $|f|\, p$, then $w f$ would be the same for all points, and one single point would be enough. One cannot have this, since one would need the answer to build it. But it shows the direction: go where $f$ and $p$ are large *together*. For the chance above 5, that is right above 5, since $p$ falls fast.

### The effective number

If all $w_n$ are equal, $N_{\text{eff}} = N$. If one is far larger than all others, it is close to 1. In general, it is the $N$ for which a plain mean would have about the same error, as long as $f$ and the weights have little to do with each other. In the first part of the example they have a lot to do with each other: there the standard error is the better guide.

## Explanation

The danger is a $q$ with *thinner* ends than $p$. Then, very rarely, a point far out gets an enormous weight. In a short run it does not occur, all looks well, and the answer is wrong. So $q$ should be rather too wide than too narrow. In many dimensions the weights nearly always degenerate, since the ratios of all axes multiply.

Reinforcement learning uses this to learn from old games: the player has changed since, so each move is weighted with the probability of the new player for it, divided by that of the old one. The method PPO keeps this quotient close to 1, for the reason above.

If $p$ is known only up to a factor, one divides by the sum of the weights instead of $N$. This has a small bias that vanishes with $N$.

## Afterwards

<details>
<summary>You draw from $q$ but want the mean under $p$. How do you correct it?</summary>

Weigh each result with $p(x) / q(x)$.

</details>

<details>
<summary>What does an effective number of 5 among 10,000 weighted results tell you?</summary>

A few results decide everything. The estimate is about as good as one from 5 plain draws.

</details>

<details>
<summary>Which mistake in choosing $q$ is the dangerous one?</summary>

To make it too narrow. Then rare points have huge weights, and most runs do not even show that something is missing.

</details>
