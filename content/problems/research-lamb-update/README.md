---
name: research-lamb-update
title: Adam decides where to, the layer decides how far (LAMB)
tags: [optimization, large-batches, transformers]
difficulty: Intermediate
---

## Statement

[LARS](research-lars-update) gives every layer a step in proportion to its own length, and trains networks for pictures with huge batches. For transformers it fails: within one layer, some weights have gradients that are a thousand times smaller than those of others, and [Adam](dl-training-adam-full-update) is needed to treat them alike. *LAMB* takes the direction from Adam and the length from the layer.

For step $t$ (1 for the first), with the averages $m$ and $v$ of the layer:

$$m \leftarrow \beta_1 m + (1 - \beta_1)\, g, \qquad v \leftarrow \beta_2 v + (1 - \beta_2)\, g^2$$

$$r = \frac{m / (1 - \beta_1^t)}{\sqrt{v / (1 - \beta_2^t)} + \epsilon} + \lambda w, \qquad w \leftarrow w - \text{lr} \cdot \frac{\lVert w \rVert}{\lVert r \rVert}\, r$$

$\lVert \cdot \rVert$ is the root of the sum of all squares of the layer, and $\lambda$ the weight decay.

Write `lamb_step(w, g, m, v, t, lr, beta1=0.9, beta2=0.999, eps=1e-6, decay=0.01)` for one layer. The four arrays have the same shape. It returns the triple of the new `w`, `m` and `v`. `update_moments` and `bias_correct` are there for you.

### Example

Three layers of a network: a table with large weights, a matrix with small ones, and biases that start at 0. By which share of its length does the first step change each? In Adam, a step moves every number by about the learning rate.

```python
rng = np.random.default_rng(0)
layers = {"table": rng.normal(0, 2, (1000, 64)),
          "matrix": rng.normal(0, 0.005, (64, 64)), "bias": np.zeros(64)}
for name, w in layers.items():
    g, zero = rng.normal(size=w.shape), np.zeros(w.shape)
    new, _, _ = lamb_step(w, g, zero, zero, 1, lr=0.01)
    size = np.linalg.norm(w)
    if size:
        adam, lamb = 0.01 * np.sqrt(w.size), np.linalg.norm(new - w)
        print(name, f"Adam {adam / size:.1%}, LAMB {lamb / size:.1%}")
    else:
        print(name, "moves by", np.abs(new).max().round(3))
```

```text output
table Adam 0.5%, LAMB 1.0%
matrix Adam 199.7%, LAMB 1.0%
bias moves by 0.01
```

### Rules

- If `w` or `r` is 0 everywhere, the quotient of the lengths is taken as 1. So a layer of zeros takes the step of Adam.
- The returned averages are the uncorrected ones.
- New arrays are returned, and nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: the order</summary>

The averages first, then the correction, then $r$ with the decay in it. Only now are the two lengths known.

</details>

<details>
<summary>Hint 2: how long is the step?</summary>

What is the length of $\frac{\lVert w \rVert}{\lVert r \rVert}\, r$? This tells you how to test your function without computing anything by hand.

</details>

## Theory

### Two kinds of balance

Adam balances the weights *within* a layer. Each is divided by the size of its own gradients, so at the first step every number of $r$ is close to $\pm 1$, however small its gradient is. But then every number of every layer moves by about the learning rate. For weights around 2 this is little, for weights around 0.005 it turns everything upside down.

LAMB balances the layers *among each other*. The length of its step is

$$\text{lr} \cdot \frac{\lVert w \rVert}{\lVert r \rVert} \cdot \lVert r \rVert = \text{lr} \cdot \lVert w \rVert$$

A learning rate of 0.01 says: every layer changes by one percent in each step.

### What it was for

BERT was trained for about three days, in 1,000,000 steps with batches of 512 texts. With LAMB, the paper used batches of up to 65,536 texts. Then 8,599 steps were enough, and on 1,024 processors they took 76 minutes. With LARS, the same training diverged at a batch of 32,768.

## Explanation

The decay belongs into $r$ *before* the length is taken. It then changes the direction of the step, and not its length. In [AdamW](dl-training-adamw-decoupled-weight-decay), the decay is an extra pull that comes on top of the step.

The case of the zeros is no detail. Biases start at 0, and so do the last matrices of many blocks. Their length is 0, and the formula would keep them there forever.

What LAMB gives up: the steps do not get shorter when the gradient fades. The learning rate has to fall to 0 at the end, and [a warmup](dl-training-lr-warmup-cosine-decay) at the beginning is needed too. With usual batch sizes it brings no gain over AdamW, and it is seldom used there.

Biases and the scales of the layer norms are often left out of both, the decay and the quotient.

## Afterwards

<details>
<summary>What does LAMB take from Adam, and what from the weights of the layer?</summary>

The direction of the step from Adam, in which each weight is divided by the size of its own gradients. The length from the layer: the learning rate times the length of its weights.

</details>

<details>
<summary>A learning rate of 0.01 in LAMB: what does it mean?</summary>

Each layer changes by one percent of its length in every step.

</details>

<details>
<summary>What would happen to biases that start at 0 without a special rule?</summary>

They would stay at 0, since the length of the step is in proportion to the length of the weights. So the quotient is set to 1 in this case.

</details>
