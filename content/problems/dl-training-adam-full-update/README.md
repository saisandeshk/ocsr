---
name: dl-training-adam-full-update
title: Every weight takes steps of its own size
tags: [deep-learning, optimizers]
difficulty: Intermediate
---

## Statement

In one network the gradients of some weights are a thousand times as large as those of others. No learning rate fits all of them. Adam divides the direction of each weight by the size that its gradients have had lately:

$$w \leftarrow w - \eta \, \frac{\hat m}{\sqrt{\hat v} + \epsilon}$$

$\hat m$ and $\hat v$ are the corrected averages of the gradient and of its square. `update_moments` and `bias_correct` from [the problem on them](dl-training-adam-bias-correction) are there for you.

Write `adam_step(params, grads, m_list, v_list, t, lr=0.001, beta1=0.9, beta2=0.999, eps=1e-8)`. The four lists have the same order and the same shapes. $t$ is the number of the step, 1 for the first, and the averages are 0 before it. It returns `(new_params, new_m_list, new_v_list)`, three lists of new arrays.

### Example

Two weights, one with a gradient that is a million times as large. Their first step has the same length, the learning rate.

```python
params, m, v = [np.array([1.0, 1.0])], [np.zeros(2)], [np.zeros(2)]
grads = [np.array([1000.0, -0.001])]
params, m, v = adam_step(params, grads, m, v, t=1, lr=0.1)
print(params[0].round(4))
```

```text output
[0.9 1.1]
```

### Rules

- The averages that you return are the uncorrected ones. They are the state for the next step.
- $\epsilon$ is added after the square root.
- What is passed in stays as it is.

### Hints

<details>
<summary>Hint 1: three moves for each array</summary>

Update the averages, correct both of them, take the step. Which of the values go into the next call?

</details>

<details>
<summary>Hint 2: which $\beta$ for which average?</summary>

Each average is corrected with the $\beta$ that it was made with.

</details>

## Theory

### How long is a step?

At the first step $\hat m = g$ and $\hat v = g^2$, so the step is $\eta \, g / |g|$: the learning rate, with the sign of the gradient. How large the gradient is does not matter at all.

Later the quotient says how much the last gradients agree. If they all point the same way, $\hat m$ is as large as $\sqrt{\hat v}$, and the step is a full $\eta$. If they point here and there, $\hat m$ is near 0 while $\hat v$ is not, and the step is short. So $\eta$ is about the longest step that a weight takes, which makes it much less of a guess than for plain steps. A network with 0.001 trains more often than not.

## Explanation

$\epsilon$ keeps the division in order when a weight has had no gradient at all, as a row of an embedding for a token that did not come up. Its $\hat v$ is 0, and without $\epsilon$ the step would be $0 / 0$. Added inside the root, $\sqrt{\hat v + \epsilon}$, it would be $\sqrt{10^{-8}} = 10^{-4}$ and slow down every weight with small gradients.

Adam needs two more numbers for each weight, so an optimizer for a network of 7 billion weights holds 14 billion numbers. This, and not the network, is often what does not fit on the graphics card.

`t` is part of the state as well. If you go on from saved averages with `t = 1`, they are divided by 0.1 and 0.001 once more, and the first step goes far astray.

## Afterwards

<details>
<summary>How long is Adam's first step for a weight?</summary>

As long as the learning rate, whatever the size of the gradient, because $\hat m / \sqrt{\hat v}$ is $g / |g|$.

</details>

<details>
<summary>How much memory does Adam need, compared with the weights?</summary>

Twice as much in addition: two averages for each weight.

</details>

<details>
<summary>When does Adam take short steps, although the gradients are large?</summary>

When they point in different directions. They cancel in the average of the gradient, and not in that of its square.

</details>
