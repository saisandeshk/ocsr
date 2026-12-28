---
name: research-dpo-loss
title: One vote in ten is wrong
tags: [preferences, loss, gradients]
difficulty: Intermediate
---

## Statement

People who compare answers make mistakes, and they disagree. If one asks again a week later, a tenth of the votes or more turn around. [DPO](lm-dpo-loss) knows nothing of that. Its loss for a pair is $-\ln \sigma(m)$, where the *margin* $m$ says by how much the model prefers the chosen answer. This loss is never content: the larger the margin, the smaller the loss, forever, also for a pair whose vote was a slip of the finger.

If one says honestly that a vote is wrong with the probability $\varepsilon$, the loss becomes a mix of both possibilities:

$$L(m) = -(1 - \varepsilon) \ln \sigma(m) - \varepsilon \ln \sigma(-m)$$

- `careful_loss(margins, eps)` returns the mean of $L$ over all pairs, for margins $(N,)$, as a `float`.
- `careful_gradient(margins, eps)` returns the derivative of this mean with respect to each margin, $(N,)$.
- `content_at(eps)` returns the margin at which $L$ is smallest, a `float`. With $\varepsilon = 0$ it is `math.inf`.

### Example

Without doubt, the pull gets weaker but never ends. With one wrong vote in ten, it turns around at a margin of 2.2.

```python
margins = np.array([0.0, 1.0, 2.0, 5.0, 20.0])
for eps in (0.0, 0.1):
    pull = -5 * careful_gradient(margins, eps)
    print(f"eps {eps}: pull {pull.round(3)}  content at {content_at(eps):.2f}")
```

```text output
eps 0.0: pull [0.5   0.269 0.119 0.007 0.   ]  content at inf
eps 0.1: pull [ 0.4    0.169  0.019 -0.093 -0.1  ]  content at 2.20
```

### Rules

- $0 \le \varepsilon < \frac12$.
- Margins can be 1,000 in either direction without an overflow and without `inf` in the loss.
- `margins` is not changed.

### Hints

<details>
<summary>Hint 1: the logarithm of a sigmoid</summary>

$-\ln \sigma(m) = \ln(1 + e^{-m})$, which is `np.logaddexp(0, -m)`. For the second term, turn the sign of $m$ around.

</details>

<details>
<summary>Hint 2: the derivative gets short</summary>

The derivative of $-\ln \sigma(m)$ is $\sigma(m) - 1$, and that of $-\ln \sigma(-m)$ is $\sigma(m)$. Add them up with their weights and simplify.

</details>

<details>
<summary>Hint 3: where it is 0</summary>

At the lowest point, $\sigma(m)$ has a certain value. Solve for $m$.

</details>

## Theory

### What the model is asked for now

The derivative is $\sigma(m) - (1 - \varepsilon)$. It is 0 when $\sigma(m) = 1 - \varepsilon$, that is, when the model believes in the vote exactly as much as the vote deserves:

$$m^* = \ln \frac{1 - \varepsilon}{\varepsilon}$$

For $\varepsilon = 0.1$, these are the odds of 9 to 1, a margin of 2.2. A model that is more certain than that is pulled back.

### Noise and learning by heart

A pair with a wrong vote contradicts all similar pairs. To fit it, a large model has to learn this one pair by heart, and DPO rewards it for that. In the example, a margin of 5 still pulls, and with $\varepsilon = 0.1$ the pull goes the other way. So the model spends its strength on what many pairs have in common.

This is the same thought as *label smoothing* in classification: the target is 0.9 and not 1.

## Explanation

The loss no longer goes to 0. Its lowest value is the entropy of a coin with $\varepsilon$, 0.325 for one in ten. If the loss of a training falls below that, something is wrong with the calculation.

The value of $\varepsilon$ can be measured: show some pairs a second time and count how often the vote turns. If two people disagree in 20 % of the pairs, that is an upper limit for how certain a model should ever be.

[IPO](lm-preference-loss-variants) reaches the same goal in another way. It names the margin that is enough. Here it follows from the share of wrong votes.

## Afterwards

<details>
<summary>What is the loss of DPO asking of a pair whose vote was a mistake?</summary>

The same as of every other: a margin as large as possible. A large model can only do that by learning the pair by heart.

</details>

<details>
<summary>What changes if the loss assumes that a tenth of the votes are wrong?</summary>

It has a lowest point, at the odds of 9 to 1. A model that is more certain is pulled back.

</details>
