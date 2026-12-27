---
name: dl-training-adamw-decoupled-weight-decay
title: Shrinking weights without asking Adam
tags: [deep-learning, optimizers, regularization]
difficulty: Advanced
---

## Statement

Weights that no gradient needs should not stay large. A small pull toward 0 in every step, called weight decay, takes care of that, and networks do better on new data with it.

For plain steps it is the same whether you add $\lambda w$ to the gradient or shrink the weight by itself. For [Adam](dl-training-adam-full-update) it is not. What is added to the gradient goes into both averages, and Adam divides it by the size of the gradients. A weight with large gradients is then hardly pulled at all. AdamW keeps the pull away from the averages:

$$w \leftarrow w - \eta \lambda w - \eta \, \frac{\hat m}{\sqrt{\hat v} + \epsilon}$$

Write `adamw_step(params, grads, m_list, v_list, t, lr=0.001, beta1=0.9, beta2=0.999, eps=1e-8, weight_decay=0.01)`. It takes and returns what `adam_step` does: `(new_params, new_m_list, new_v_list)`. `adam_step` is there for you.

### Example

Two weights of the same size, with a small and a large gradient. Compared with Adam, both are pulled by the same amount, $0.1 \cdot 0.5 \cdot 10 = 0.5$.

```python
zero = lambda: [np.zeros(2)]
params, grads = [np.array([10.0, 10.0])], [np.array([0.01, 100.0])]
adam, _, _ = adam_step(params, grads, zero(), zero(), 1, lr=0.1)
adamw, _, _ = adamw_step(params, grads, zero(), zero(), 1, lr=0.1, weight_decay=0.5)
print(adam[0].round(3), adamw[0].round(3))
```

```text output
[9.9 9.9] [9.4 9.4]
```

### Rules

- The averages are those of the gradients alone. They are the same as without weight decay.
- The pull is relative to the weight before this step, and it is multiplied by the learning rate.
- What is passed in stays as it is.

### Hints

<details>
<summary>Hint 1: what is new?</summary>

Compare the formula with that of Adam. Which part is there already, and what is added to it?

</details>

<details>
<summary>Hint 2: before or after?</summary>

The new part depends on the weight. If you take Adam's step first, which weight do you have in your hands then?

</details>

## Theory

### Why the pull must not go through the averages

Suppose a weight has gradients of about 100, and $\lambda w = 0.1$ is added to them. The averages see 100.1. Divided by their size, the step is $\eta \cdot 1$, as before. The pull is gone. For a weight with gradients of 0.01 the same 0.1 is ten times as large as the gradient and sets the direction almost alone.

So the weights that are used most are held back least, which is the opposite of what one wants. Taken out of the averages, the pull multiplies every weight by the same $1 - \eta \lambda$, whatever its gradients are.

## Explanation

The decay can be taken off first, and Adam's step starts from the smaller weight. The result is the same as in the formula, because Adam's step does not depend on the weight itself, only on its gradient.

A weight without a gradient shrinks with every step, by a hundredth of the learning rate with the usual $\lambda = 0.01$. In practice biases and the scales of normalization layers are left out. They are few, and pulling a scale toward 0 works against what it is there for. Optimizers take groups of parameters for this, with a decay for each.

`torch.optim.Adam` has an argument `weight_decay` too, and it does the other thing: it adds $\lambda w$ to the gradient. The two differ by one letter in the name, and it is worth checking which one a program uses.

## Afterwards

<details>
<summary>What is the difference between `Adam(weight_decay=0.01)` and `AdamW(weight_decay=0.01)`?</summary>

The first adds the pull to the gradient, where Adam divides it by the size of the gradients. The second takes it off the weight directly, so all weights shrink by the same share.

</details>

<details>
<summary>Which parameters usually get no weight decay?</summary>

Biases, and the scales and shifts of normalization layers.

</details>
