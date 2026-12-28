---
name: research-goyal-warmup
title: A larger batch needs larger steps, but not at once
tags: [training, learning-rate, papers]
difficulty: Beginner
---

## Statement

With 32 times as many GPUs, one can take a batch that is 32 times larger, and an epoch then has 32 times fewer steps. If each step is as long as before, training gets nowhere near as far. In 2017, Goyal and others trained a ResNet-50 on ImageNet in one hour with two rules, which are still in use.

- **Scale.** If the batch is $k$ times larger, take a learning rate $k$ times larger.
- **Warm up.** Right at the start, such a rate is too large. Begin with the rate of the small batch, and let it grow in a straight line to the large one over the first epochs.

Later the rate is divided by 10 at a few points, as with a small batch.

Write `learning_rate(epoch, batch, base=0.1, reference=256, warmup=5, drops=(30, 60, 80))`. `epoch` says how many epochs are done and may be a fraction, such as 2.5. `base` is the rate that suits a batch of `reference` images. With the *target* $\text{base} \cdot \text{batch} / \text{reference}$, return

- before the epoch `warmup`: the value on the straight line from `base` at epoch 0 to the target at epoch `warmup`,
- from then on: the target, divided by 10 for each number in `drops` that `epoch` has reached.

### Example

The values from the paper: 0.1 for 256 images and 3.2 for 8,192.

```python
for batch in (256, 8192):
    rates = [learning_rate(e, batch) for e in (0, 2.5, 5, 29.9, 30, 60, 80)]
    print([round(r, 6) for r in rates])
```

```text output
[0.1, 0.1, 0.1, 0.1, 0.01, 0.001, 0.0001]
[0.1, 1.65, 3.2, 3.2, 0.32, 0.032, 0.0032]
```

### Rules

- "Reached" means that `epoch` is equal to the number or larger.
- `warmup` can be 0. Then the target applies from the start. All drops come after the warmup.
- The result is a `float`.

### Hints

<details>
<summary>Hint 1: a point on a line</summary>

After a share $s$ of the warmup, from 0 to 1, how much of the way from `base` to the target is done?

</details>

<details>
<summary>Hint 2: counting the drops</summary>

How many of the numbers in `drops` are not larger than `epoch`?

</details>

## Theory

### Why k times the batch and k times the rate

Take $k$ steps with a small batch, with the gradients $g_1, \dots, g_k$ and the rate $\eta$. The weights move by

$$-\eta\,(g_1 + g_2 + \dots + g_k)$$

One step with all these examples at once uses their mean gradient, $\frac{1}{k}(g_1 + \dots + g_k)$, and the rate $\eta'$. The two agree if $\eta' = k\eta$.

There is one catch. In the first case, each $g_i$ is computed at another point, since the weights have moved in between. The rule holds as long as the gradient changes little on the way.

### Why this fails at the start

In the first epochs, the weights and the gradients change fast, and the assumption is wrong. A rate of 3.2 can then throw the training off at once. After a few epochs, the gradients of one step and the next are alike, and the large step does what the many small ones would have done.

## Explanation

The line starts at `base`, not at 0. The small rate is known to work with a small batch, and with a large one the gradient is even more reliable. Many programs start near 0 today. This works as well, and for Transformers with Adam it is the usual way.

The rate here changes from step to step and not from epoch to epoch. With a jump after each epoch, the first jumps would be the largest in proportion, and it is exactly the jumps that one wants to avoid.

The rule has an end. In the paper, the error stays at 23.6 to 23.8 percent up to a batch of 8,192. At 16,384 it is 24.8, and at 65,536 it is 34.0. Beyond some size, a larger batch only makes the average more exact, and the direction was exact enough before. For Adam, one often multiplies by $\sqrt{k}$ instead of $k$.

## Afterwards

<details>
<summary>You make the batch four times larger and train with SGD. What does the scaling rule say about the learning rate?</summary>

Make it four times larger as well. One step then moves the weights about as far as four steps before.

</details>

<details>
<summary>Why does a large learning rate need a warmup?</summary>

At the start, the gradient changes quickly from step to step. One large step is then not the same as many small ones, and training can fall apart.

</details>

<details>
<summary>Does the scaling rule hold for any batch?</summary>

No. Beyond some size the error grows. In the paper on ImageNet, this begins above 8,192 images.

</details>
