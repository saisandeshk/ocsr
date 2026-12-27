---
name: evaluation-bayesian-optimization
title: Where to try next (expected improvement)
tags: [model-selection, optimization]
difficulty: Advanced
---

## Statement

One training run takes a night, so you cannot try a hundred learning rates. After three runs, you know something: around the best of them, it is probably good too, and far away from all three, anything is possible. *Bayesian optimization* turns this into a rule. A model of the scores gives, for each candidate, a mean $\mu$ and a standard deviation $\sigma$. The next run goes where the score can be expected to rise the most above the best one so far, $b$:

$$\text{EI} = E\big[\max(f - b,\ 0)\big] = (\mu - b)\,\Phi(z) + \sigma\,\varphi(z), \qquad z = \frac{\mu - b}{\sigma}$$

$f$ is the unknown score, normally distributed with $\mu$ and $\sigma$. $\Phi$ is the area of the normal curve to the left of $z$, and $\varphi$ its height at $z$. Higher scores are better.

Write

- `expected_improvement(mean, std, best)`: the EI of each candidate. `mean` and `std` have the shape $(M,)$.
- `search(score, candidates, tried, rounds)`: the whole loop. `candidates` has the shape $(M,)$, `tried` is a list of indices to begin with, and `score(x)` is the expensive run. Return the list of all indices that were tried, in order: those in `tried`, then one for each round.

### Example

The score has its top at 0.57. After runs at 0, 0.5 and 1, the second new run hits it. Then the search also looks at places about which it knows little.

```python
score = lambda x: float(np.sin(3 * x) - (2 * x - 1) ** 2 + x)
grid = np.linspace(0, 1, 101)
order = search(score, grid, tried=[0, 50, 100], rounds=5)
print([round(float(grid[i]), 2) for i in order])
print(max(range(101), key=lambda i: score(grid[i])))
```

```text output
[0.0, 0.5, 1.0, 0.63, 0.57, 0.31, 0.58, 0.83]
57
```

### Rules

- Where `std` is 0, the score is known: its EI is $\max(\mu - b, 0)$. No warnings from NumPy, no `nan`.
- In each round, take the candidate with the largest EI among those not tried yet, and the first of several equal ones.
- `score` is called once for each index in the result, and never twice for the same one. There are always enough candidates.
- `posterior(x, y, at)` in the starter gives `(mean, std)` at the places `at`, from the scores `y` at the places `x`. `normal_cdf` and `normal_pdf` work on arrays.

### Hints

<details>
<summary>Hint 1: dividing where it is allowed</summary>

Replace the zeros in `std` by 1 before you divide, and take the other formula there at the end, with `np.where`.

</details>

<details>
<summary>Hint 2: one round</summary>

What is known: the places and the scores so far. From it follow mean and std for all candidates, then the EI, then one index. How do you keep it from choosing one that was tried?

</details>

## Theory

### Where the formula comes from

Write $f = \mu + \sigma u$ with a standard normal $u$. The gain is positive if $u > -z$. So

$$\text{EI} = \int_{-z}^{\infty} (\mu - b + \sigma u)\, \varphi(u)\, du = (\mu - b)\,\Phi(z) + \sigma\,\varphi(z)$$

because $\int_{-z}^\infty \varphi = \Phi(z)$ and $\int_{-z}^\infty u\,\varphi(u)\,du = \varphi(z)$.

### Two reasons to go somewhere

The first part is large where the mean is above the best: *it is good there*. The second is large where $\sigma$ is large: *nobody knows*. No knob is needed to weigh the two. At the beginning, all of it is unknown, and the search spreads out. Later, it closes in on the top.

The model behind it is a Gaussian process: a bell-shaped curve says how much two places have to do with each other. Close ones have nearly the same score, and with growing distance, a known score says less and less.

## Explanation

`posterior` is fitted anew in each round, which is cheap compared to a training run. The loop itself needs only a few lines.

For one or two settings, a model of the scores saves many runs. With ten settings of which two matter, [random search](evaluation-random-search) is hard to beat, and it can use a hundred machines at once. Bayesian optimization waits for each result.

Real tools (Optuna, BoTorch, Ax) learn the width of the bell from the data, deal with noise, and work with logarithms of learning rates. A step from 0.001 to 0.002 matters as much as one from 0.1 to 0.2.

## Afterwards

<details>
<summary>What does "expected improvement" say about a candidate?</summary>

By how much its score is expected to exceed the best one so far, where everything below the best counts as 0. It is large where the mean is high or where little is known.

</details>

<details>
<summary>When does it pay to use a model of the scores instead of random search?</summary>

When each run is expensive, there are few settings that matter, and the runs come one after the other.

</details>
