---
name: research-preference-segment-return
title: Nobody can write down what a good backflip is (a reward from comparisons)
tags: [reinforcement-learning, research, alignment]
difficulty: Intermediate
---

## Statement

An agent is to learn a backflip. Which reward does it get in each step? Nobody can say it in a formula. But anybody who sees two short clips can say which one looks more like a backflip. Christiano and others showed in 2017 that this is enough: 900 such answers, less than an hour of work. This paper is where the training of today's language models with human feedback begins.

The idea: each step of a clip has some unknown reward, and the clip with the larger *sum* is preferred, though not always. Each step is described by $D$ numbers $x_t$, and its reward is $w \cdot x_t$ with weights that are to be learned. For the clips $A$ and $B$:

$$p = P(A \text{ is better}) = \sigma\Big(\sum_t w \cdot a_t - \sum_t w \cdot b_t\Big), \qquad \sigma(z) = \frac{1}{1 + e^{-z}}$$

The person says $y = 1$ if $A$ is better, 0 if $B$ is, and 0.5 if both are equally good. The loss is the mean of $-y \ln p - (1 - y) \ln(1 - p)$ over all pairs.

Write two functions. `A` and `B` have the shape $(N, T, D)$: $N$ pairs of clips with $T$ steps each. `y` has the shape $(N,)$.

- `loss_and_slope(w, A, B, y)` returns the loss and its gradient with respect to `w`, $(D,)$.
- `learn(A, B, y, steps, lr)` begins with zeros, makes so many steps of gradient descent, and returns the weights.

### Example

The hidden reward of a walker: forward is good, falling is bad, and the third number does not matter. The person sees only whole clips and is not always consistent.

```python
rng = np.random.default_rng(0)
hidden = np.array([1.0, -2.0, 0.0])
A, B = rng.normal(size=(2, 1000, 25, 3)) * 0.4
sure = 1 / (1 + np.exp(-(A - B).sum(axis=1) @ hidden))
y = (rng.random(1000) < sure).astype(float)

w = learn(A, B, y, steps=300, lr=0.5)
print("weights:", w.round(2))
steps = np.array([[1.0, 0.0, 0.3], [0.0, 1.0, 0.3]])
print("reward of a step forward and of a fall:", (steps @ w).round(2))
print("agrees with the person:", np.mean((((A - B).sum(axis=1) @ w) > 0) == y))
```

```text output
weights: [ 1.12 -2.13 -0.02]
reward of a step forward and of a fall: [ 1.11 -2.14]
agrees with the person: 0.922
```

### Rules

- The loss has to be right for differences of 1,000 and more as well: no `inf`, no `nan`, no warnings.
- The gradient is that of the mean over the pairs, not of the sum.

### Hints

<details>
<summary>Hint 1: what of a clip matters?</summary>

The reward is linear, so the sum over the steps can be drawn inside: $\sum_t w \cdot a_t = w \cdot \sum_t a_t$. After that, each pair is a single row, the difference of two sums.

</details>

<details>
<summary>Hint 2: a logarithm that does not break</summary>

$-\ln \sigma(z) = \ln(1 + e^{-z})$ and $-\ln(1 - \sigma(z)) = \ln(1 + e^{z})$. `np.logaddexp(0, z)` calculates $\ln(1 + e^z)$ for any size of $z$.

</details>

## Theory

### From the whole to the parts

The person never says anything about a single step. But the same kinds of steps occur in many clips, once in the better one and once in the worse. Only a reward that is right for the steps explains all the comparisons of the clips. So the steps get their numbers, though only sums were judged.

What a comparison cannot see: if each step gets 5 more, both sums grow by the same amount, and nothing changes. So the reward is known only up to such a constant. An agent that can end the game early should be given a reward with the mean 0, or it learns to live long or to die soon.

### The gradient

With $d_i$ as the difference of the two sums, it is $\frac1N \sum_i (p_i - y_i)\, d_i$. This is the logistic regression that you know, with the pairs as rows. $y = 0.5$ needs no special case.

## Explanation

The weights come out larger or smaller than the hidden ones, depending on how consistent the person is. Somebody who often answers at random makes all weights smaller. The order of good and bad stays.

In the paper, the reward is a network, and the agent and the reward learn at the same time. The person is shown clips of what the agent does *now*. If one learned the reward once and then let the agent work with it for a long time, it would find things that the reward likes and no person does. This is [what happens](rl-alignment-reward-hacking-goodharts-law) when a measure becomes the goal.

For language models a clip is a whole answer, and the reward is given to it as a whole, by a model that reads it. The rest is the same: [two answers, and somebody says which is better](rl-alignment-reward-modeling-bradley-terry).

## Afterwards

<details>
<summary>How can one learn a reward for each step if people only compare whole clips?</summary>

The model adds up its rewards over each clip, and the clip with the larger sum should be the preferred one. Over many comparisons, only a sensible reward for the steps explains all answers.

</details>

<details>
<summary>What can one not learn from comparisons of clips of equal length?</summary>

A constant that is added to the reward of every step. It cancels in each comparison.

</details>
