---
name: dl-training-lr-warmup-cosine-decay
title: Up in a line, down in a wave
tags: [deep-learning, optimizers, schedules]
difficulty: Beginner
---

## Statement

Nearly every large language model has been trained with the same curve for its learning rate: up in a straight line, then down along half a cosine.

At the beginning the weights are random and the averages of the optimizer have seen nothing. Large steps would lead anywhere. At the end small steps are needed to settle in a good place instead of jumping around it.

Write the two parts and put them together. A step is a number from 0 on.

- `linear_warmup_lr(step, warmup_steps, base_lr)` goes from 0 at step 0 to `base_lr` at `warmup_steps`, in a straight line, and stays there.
- `cosine_decay_lr(step, total_steps, base_lr, min_lr=0.0)` goes from `base_lr` at step 0 to `min_lr` at `total_steps`, and stays there:

$$\text{min} + \tfrac{1}{2} (\text{base} - \text{min}) \left(1 + \cos \left(\pi \, \frac{\text{step}}{\text{total}} \right) \right)$$

- `warmup_cosine_lr(step, warmup_steps, total_steps, base_lr, min_lr=0.0)` warms up for the first `warmup_steps`, and decays in those that are left. `total_steps` counts both.

### Example

Four steps up and eight down, with 1 at the top and 0.1 at the end.

```python
print([round(warmup_cosine_lr(s, 4, 12, 1.0, 0.1), 3) for s in range(0, 13, 2)])
```

```text output
[0.0, 0.5, 1.0, 0.868, 0.55, 0.232, 0.1]
```

### Rules

- At `warmup_steps` the rate is `base_lr`, and at `total_steps` it is `min_lr`. After that it stays, also if the training goes on.
- `warmup_steps` may be 0. Then the decay begins at once.
- The three functions return a `float`.

### Hints

<details>
<summary>Hint 1: how far along?</summary>

Both parts depend on one number, the share of the way that is behind you. How do you keep it from going above 1?

</details>

<details>
<summary>Hint 2: the ends of the wave</summary>

What are $\cos 0$ and $\cos \pi$? Put them into the formula and see what comes out at both ends.

</details>

<details>
<summary>Hint 3: where the second part begins</summary>

The decay counts from 0. Which step is its first, and how many has it got?

</details>

## Theory

### Why a cosine?

A straight line down would work too, and often does. The cosine is flat at both ends. It stays near the full rate for a while, falls fastest in the middle, where it has the mean of both ends, and spends its last steps near the minimum. There the training settles. It has no corner and nothing to choose except where it begins and ends.

### Why warm up at all?

In the first steps the averages of [Adam](dl-training-adam-full-update) rest on very few gradients. The one for the squares looks back on about 1,000 steps, and until then its value is a guess from a few batches. A step that is too long for that reason can push the weights to a place from which they do not come back. The deeper the network, the more it needs this.

## Explanation

`min(1.0, step / total)` does the staying: at 1 the cosine is $-1$, and what is left is `min_lr`.

The mistake in putting the two together is a jump. If the decay starts with the step of the whole training instead of its own, it begins somewhere down the wave, and the rate drops from one step to the next. Look at a schedule before you use it: compute all its values and draw them.

With `warmup_steps=0` the first branch is never taken, since no step is below 0. Without that care, the division by `warmup_steps` fails.

Many programs start at step 1, or use `(step + 1) / warmup_steps`, because a rate of 0 wastes the first batch. In a run of 100,000 steps this makes no difference.

## Afterwards

<details>
<summary>What is the learning rate of a cosine decay in the middle, compared with both ends?</summary>

Their mean, because $\cos(\pi / 2) = 0$. Before that it falls slower than a line, then faster, then slower again.

</details>

<details>
<summary>Why does one begin with a small learning rate?</summary>

The weights are random, and the averages in the optimizer rest on few gradients. Long steps in the wrong direction at the beginning can ruin the whole run.

</details>
