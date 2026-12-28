---
name: research-trpo-gaussian-kl
title: A step as large as trust allows
tags: [reinforcement-learning, optimization, probability]
difficulty: Advanced
---

## Statement

A robot arm chooses an angle by chance, from a normal distribution, and learns to move the mean of this distribution. How far may it move in one step? The same change of 0.1 means nothing if the angles scatter by 2, and everything if they scatter by 0.01. So one should not measure the step in the numbers that are changed, but in how much the *behavior* changes. That is the KL divergence between the old and the new distribution. A *trust region* is a limit for it.

The robot has $d$ joints with independent normal distributions, with means $\mu$ and standard deviations $\sigma$, both $(d,)$.

- `kl(mu_new, sigma_new, mu_old, sigma_old)` returns the divergence of the new behavior from the old one, a `float`. For one joint it is

$$\ln \frac{\sigma_{\text{old}}}{\sigma_{\text{new}}} + \frac{\sigma_{\text{new}}^2 + (\mu_{\text{new}} - \mu_{\text{old}})^2}{2\, \sigma_{\text{old}}^2} - \frac12$$

  and for independent joints, the parts add up.
- `trusted_step(grad, sigma, limit)` returns the change of the means, $(d,)$, that raises the reward most among all changes with a divergence of at most `limit`. `grad` is the gradient of the reward with respect to the means, and the reward changes by `grad` times the change. The $\sigma$ stay as they are.
- `plain_step(grad, sigma, limit)` goes along the gradient itself, exactly as far as the same limit allows.

If the gradient is 0, both steps are 0.

### Example

Two joints. The first one scatters widely and the second hardly. Both have the same gradient. With the same change of behavior, the trusted step wins much more.

```python
grad, sigma, mu = np.array([1.0, 1.0]), np.array([1.0, 0.05]), np.zeros(2)
for step in (plain_step(grad, sigma, 0.01), trusted_step(grad, sigma, 0.01)):
    changed = kl(mu + step, sigma, mu, sigma)
    print(step.round(4), f"divergence {changed:.3f}, gain {grad @ step:.3f}")
```

```text output
[0.0071 0.0071] divergence 0.010, gain 0.014
[0.1412 0.0004] divergence 0.010, gain 0.142
```

### Rules

- All $\sigma$ are above 0, and `limit` is above 0.
- Both steps use up the limit completely, up to rounding.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: the divergence of a pure move</summary>

If $\sigma$ stays the same, most of the formula cancels. What is left for a change $\Delta$ of the means? It is a sum of squares, each with a weight.

</details>

<details>
<summary>Hint 2: another ruler</summary>

Measure each joint in units of its own $\sigma$: $u_i = \Delta_i / \sigma_i$. In these units, the limit is a ball, and the direction that gains most is the gradient, also written in $u$. Then go back.

</details>

<details>
<summary>Hint 3: how far</summary>

Take any direction $v$ and go $c \cdot v$. The divergence grows with $c^2$. For which $c$ does it reach the limit?

</details>

## Theory

### The best direction is not the gradient

For a pure move, the divergence is $\frac12 \sum_i \Delta_i^2 / \sigma_i^2$. So one looks for the largest $\sum_i g_i \Delta_i$ under this limit. In units of $\sigma$, that is $\sum_i (g_i \sigma_i)\, u_i$ with $\frac12 \lVert u \rVert^2 \le \delta$. In a ball, the best direction is that of the vector itself, $u \propto g \sigma$. Back in the old units:

$$\Delta_i \propto \sigma_i^2\, g_i$$

The gradient is stretched where the behavior is uncertain, since a move there changes little.

### The natural gradient

The matrix with $\frac{1}{\sigma_i^2}$ on its diagonal is the *Fisher information* $F$ of this distribution. In general, the divergence of a small change is $\frac12 \Delta^\top F \Delta$, and the best direction is $F^{-1} g$, the *natural gradient*. It does not depend on how one writes the parameters down. Whether the angle is given in degrees or in radians, the arm moves the same way. For the plain gradient, that is not so.

## Explanation

For a large network, $F$ has as many rows as there are weights, and nobody can write it down. TRPO, the method behind this page, solves $F x = g$ by asking only for products $F v$, which cost as much as a gradient. It works, and it is complicated. PPO took its place with a [clip](rl-alignment-ppo-clipped-surrogate-objective) that keeps the same thing roughly in check.

The divergence is not symmetric. For a pure move with equal $\sigma$, both directions give the same number. If $\sigma$ changes, they do not.

[Adam](dl-training-adam-full-update) also divides each number by a size of its own. Its squares of the gradients are a rough guess for the diagonal of $F$, and it takes the root of them, where the natural gradient would not.

## Afterwards

<details>
<summary>What does a trust region limit, and why not the size of the change itself?</summary>

How much the behavior changes, as a KL divergence. The same change of a number can mean a lot or nothing, depending on how widely the behavior scatters.

</details>

<details>
<summary>What is the natural gradient?</summary>

The direction that gains most for a given change of behavior: the gradient multiplied with the inverse of the Fisher information. For the means of normal distributions, each entry is multiplied by its variance.

</details>
