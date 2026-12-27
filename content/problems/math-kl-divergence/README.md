---
name: math-kl-divergence
title: One hill for two: wide, or on top of one?
tags: [math, information-theory, approximation]
difficulty: Intermediate
---

## Statement

Data come from two groups, so their distribution $p$ has two hills. Your model $q$ can only make one. Should it lie wide over both, or sit narrowly on top of one of them? Both are answers to "come as close to $p$ as you can". It depends on how one measures "close".

The usual measure is the *Kullback-Leibler divergence*. It says how much one pays on top, per draw, if one believes in $q$ while $p$ is true:

$$KL(p \,\|\, q) = H(p, q) - H(p) = \sum_i p_i \log_b \frac{p_i}{q_i}$$

It is 0 if both are the same, and never negative. But it is no distance: $KL(p \,\|\, q)$ and $KL(q \,\|\, p)$ differ, and they prefer different models.

Write two functions. `entropy` and `cross_entropy` from [the](math-entropy) [problems before](math-cross-entropy) are there already.

`kl_divergence(p, q, base=2.0)` returns $KL(p \,\|\, q)$ as a `float`. `p` and `q` are $(K,)$.

`closest(p, candidates, reverse=False)` returns the number of the row in `candidates`, $(M, K)$, that is closest to `p`: the $q$ with the smallest $KL(p \,\|\, q)$, or with `reverse=True` the smallest $KL(q \,\|\, p)$.

### Example

Two hills at the ends. Measured forward, the wide model wins. Measured in reverse, the one that sits on the left hill and ignores the other.

```python
p = np.array([0.48, 0.01, 0.02, 0.01, 0.48])
wide = np.full(5, 0.2)
left = np.array([0.9, 0.025, 0.025, 0.025, 0.025])
for q in (wide, left):
    print(round(kl_divergence(p, q), 3), round(kl_divergence(q, p), 3))
q = np.stack([wide, left])
print(closest(p, q), closest(p, q, reverse=True))
```

```text output
1.06 1.888
1.578 0.784
0 1
```

### Rules

- If $q_i = 0$ where $p_i > 0$, the divergence is `inf`. Where $p_i = 0$, the term is 0.
- Rounding can give something like $-10^{-16}$ for two distributions that are nearly equal. Return 0 then, and nothing negative ever.
- If several candidates are equally close, take the first one.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: from the two functions</summary>

What does the wrong belief cost, and what would the right one have cost?

</details>

<details>
<summary>Hint 2: which one comes first?</summary>

In the reverse direction, whose probabilities stand in front of the logarithm?

</details>

## Theory

### Forward: miss nothing. Reverse: claim nothing wrong

In $\sum_i p_i \log \frac{p_i}{q_i}$, a term is large where $p_i$ is large and $q_i$ small. So $q$ must have some probability everywhere that $p$ has some. To cover both hills, it has to be wide, and it also covers the valley in between, where hardly any data lie. That costs little: there $p_i$ is small.

In $\sum_i q_i \log \frac{q_i}{p_i}$, a term is large where $q_i$ is large and $p_i$ small. So $q$ must stay out of the places where $p$ has nothing. A wide hill would lie over the valley and pay. One hill alone is fine: where $q_i$ is nearly 0, the reverse direction does not mind that $p$ has a second hill.

### Never negative

This is what [the forecaster's price](math-cross-entropy) has shown: $H(p, q) \ge H(p, p)$. Nobody can do better than to believe the truth.

## Explanation

Training a model on data is the forward direction. One minimizes the cross-entropy with the data, and $H(p)$ does not depend on the model. So language models and image models must give some probability to everything that occurs, and often also to things in between, which nobody has ever seen.

Methods that draw from the model and judge the result, as variational inference and reinforcement learning do, use the reverse direction. They tend to settle on a few good answers and to forget the others. When a language model is trained with feedback, a term $KL(\text{new} \,\|\, \text{old})$ keeps it from drifting away. When [a small model learns from a large one](systems-perf-knowledge-distillation), it is usually $KL(\text{large} \,\|\, \text{small})$.

Taking the difference of two nearly equal numbers loses digits. For very close distributions one adds up the terms $p_i \log(p_i / q_i)$ directly. In PyTorch, `F.kl_div(log_q, p)` computes $KL(p \,\|\, q)$: the arguments come in the other order, and the first one is a logarithm. Many programs have got this wrong.

## Afterwards

<details>
<summary>What does $KL(p \,\|\, q)$ measure?</summary>

How many bits one pays on top, per draw, if one believes in $q$ while $p$ is true.

</details>

<details>
<summary>You fit one hill to data with two, by minimizing $KL(\text{data} \,\|\, \text{model})$. What do you get?</summary>

A wide one that covers both, and the valley between them too.

</details>

<details>
<summary>Why is the KL divergence no distance?</summary>

It changes if one exchanges $p$ and $q$.

</details>
