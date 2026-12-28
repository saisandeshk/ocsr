---
name: data-science-mcmc-metropolis-hastings
title: A walk that stays where it is likely (Metropolis)
tags: [statistics, sampling, bayes]
difficulty: Advanced
---

## Statement

You know how likely each value is, up to a constant that nobody can calculate. This is the usual state of things in Bayesian statistics: the numerator is a formula, and the denominator an integral over a thousand dimensions. Metropolis and his colleagues found a way around it in 1953. Walk around, and decide at each step whether to go, by looking only at the *ratio* of two probabilities. The constant cancels.

At the place $x$, propose a new one, $x' = x + w \cdot \varepsilon$, with $\varepsilon$ from a standard normal distribution. Go there with the probability

$$\min\left(1,\ \frac{p(x')}{p(x)}\right)$$

and otherwise stay. In both cases, write down where you are. In the long run, the walk is at each place as often as $p$ says.

![Three walks through the same distribution, with small, fitting and large steps](plot.svg)

Write two functions.

- `walk(log_p, x, steps, width, rng)` returns the pair of the places after each step, $(\text{steps},)$, and the share of the proposals that were accepted. `log_p` is a function that returns $\ln p$ up to a constant. In each step draw first `rng.normal()`, then `u = rng.random()`, and go if $\ln u < \ln p(x') - \ln p(x)$.
- `worth(samples)` says how many independent values the walk is worth. Neighbors in the walk resemble each other, so 10,000 places tell less than 10,000 independent ones. With the correlations $\rho_k$ of the samples with themselves, $k$ steps later, it is

$$\frac{N}{1 + 2 \sum_{k=1}^{K} \rho_k}, \qquad \rho_k = \frac{\sum_{t=0}^{N-k-1} (x_t - \bar x)(x_{t+k} - \bar x)}{\sum_{t=0}^{N-1} (x_t - \bar x)^2}$$

The sum ends before the first $\rho_k$ that is negative.

### Example

Two hills of different height, at -2 and 2. A quarter of all values belong to the left one.

```python
def log_p(x):
    return np.logaddexp(-2 * (x + 2) ** 2, np.log(3) - 2 * (x - 2) ** 2)

for width in (0.05, 3.0, 60.0):
    samples, accepted = walk(log_p, 2.0, 20_000, width, np.random.default_rng(0))
    print(f"width {width:5}: accepted {accepted:.2f}, left of 0: "
          f"{np.mean(samples < 0):.2f}, worth {worth(samples):.0f}")
```

```text output
width  0.05: accepted 0.97, left of 0: 0.00, worth 57
width   3.0: accepted 0.26, left of 0: 0.25, worth 1577
width  60.0: accepted 0.02, left of 0: 0.28, worth 185
```

### Rules

- `log_p` returns `-inf` where a value is impossible. Such a place is never entered. The start is possible.
- $\ln 0$ in `np.log(u)` does not happen: `rng.random()` is 0 so rarely that you can ignore it.
- `samples` has at least two different values. `worth` has to be quick for 20,000 of them.

### Hints

<details>
<summary>Hint 1: staying counts</summary>

A step without a move writes the same place down once more. This is how likely places get their large share.

</details>

<details>
<summary>Hint 2: correlations one at a time</summary>

With `c = samples - samples.mean()`, the sum for a distance `k` is `c[:-k] @ c[k:]`. Go up with `k` until the first negative one.

</details>

## Theory

### Why it comes out right

Take two places, one twice as likely as the other. From the likely one to the unlikely one, the walk goes with the probability 1/2, in the other direction always. So as many steps go one way as the other if it is at the likely place twice as often. If this holds for each pair of places, the shares do not change any more. It is called *detailed balance*.

Only the ratio is ever needed. This is why the constant plays no part.

### Steps that are too small, and too large

With small steps nearly everything is accepted, and the walk hardly moves. In the example with the width 0.05 it never leaves the right hill in 20,000 steps. Its answer, "nothing lies on the left", is wrong, and no number that one calculates from this walk alone can show it. With large steps, most proposals land where nothing is, and the walk stands still for a long time.

In between, about a quarter to a half are accepted. This is a good rule to set the width by. But the first walk in the example shows that a walk can look fine and have seen only half of the world.

## Explanation

A single long walk cannot tell you what it has not found. So one starts several, at places far from each other, and compares them. If they do not agree, none of them has walked long enough.

The first part of a walk still knows where it started. It is thrown away, a few hundred or thousand steps.

In many dimensions, a random step is nearly always a bad one. Modern programs, such as Stan and PyMC, use the gradient of $\ln p$ to propose places that are far away and still likely. That is called *Hamiltonian Monte Carlo*, and its last step is the one that you have written here.

The logarithm is not only for speed. The probability of a thousand data points is a product of a thousand small numbers, and as a number it would be 0.

## Afterwards

<details>
<summary>How can one draw from a distribution that is known only up to a constant?</summary>

With a random walk. Each proposed step is accepted with a probability that depends only on the ratio of the two densities, and there the constant cancels.

</details>

<details>
<summary>Why are 10,000 steps of such a walk worth less than 10,000 independent values?</summary>

Each place is close to the one before. The correlation between neighbors says how much less they tell.

</details>
