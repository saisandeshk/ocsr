---
name: dl-training-onecyclelr
title: The longest steps in the middle
tags: [learning-rate, schedules, training]
difficulty: Intermediate
---

## Statement

Some networks can be trained in a tenth of the usual time, if one dares to use a learning rate that would normally ruin everything. The trick is when: begin small, rise to the daring rate, and come down to almost nothing at the end. While the rate is high, the momentum is low, and the other way round, so that the two do not add up to steps that are too long.

There are `total_steps` steps, numbered from 0. The rate goes through three values,

$$\frac{\text{max}}{25} \;\longrightarrow\; \text{max} \;\longrightarrow\; \frac{\text{max}}{25 \cdot 10^4}$$

and the momentum through 0.95, 0.85 and 0.95 again. The first value belongs to step 0. The middle one belongs to step $0.3 \cdot \text{total\_steps} - 1$, and the last one to the last step, number $\text{total\_steps} - 1$. In between, both follow half a cosine.

Write two functions.

`glide(start, end, share)` goes from `start` at `share=0` to `end` at `share=1`, along half a cosine:

$$\text{end} + \tfrac{1}{2} (\text{start} - \text{end}) \big( 1 + \cos(\pi \cdot \text{share}) \big)$$

`one_cycle(step, total_steps, max_lr)` returns the pair of the learning rate and the momentum for this step, as `float`.

### Example

Twenty steps with a peak of 1. The rate is highest at step 5, since $0.3 \cdot 20 - 1 = 5$.

```python
for step in (0, 2, 5, 12, 19):
    lr, momentum = one_cycle(step, 20, 1.0)
    print(step, round(lr, 6), round(momentum, 4), round(lr / (1 - momentum), 3))
```

```text output
0 0.04 0.95 0.8
2 0.371672 0.9155 4.396
5 1.0 0.85 6.667
12 0.500002 0.9 5.0
19 4e-06 0.95 0.0
```

### Rules

- `total_steps` is at least 10, and `step` lies between 0 and `total_steps - 1`.
- The peak need not fall on a whole step. With 15 steps, it lies at 3.5: step 3 is still on the way up, step 4 on the way down.
- The tests allow a relative error of `1e-9`.

### Hints

<details>
<summary>Hint 1: how much of the way</summary>

On the way up, step $s$ has done $s / \text{peak}$ of the way. What is it on the way down, if it begins at the peak and ends at `total_steps - 1`?

</details>

<details>
<summary>Hint 2: counting</summary>

With 20 steps, which number does the last one have? What does your function return there?

</details>

## Theory

### How long the steps really are

With momentum $\beta$ and a gradient $g$ that stays the same, the velocity grows to

$$v = g + \beta g + \beta^2 g + \dots = \frac{g}{1 - \beta}$$

So the true length of a step is $\frac{\eta}{1 - \beta} |g|$. With $\beta = 0.95$ that is 20 times the learning rate, with $\beta = 0.85$ less than 7 times. The last column of the example shows it: the rate rises by a factor of 25, and the steps by about 8.

## Explanation

Long steps cannot settle in a narrow valley. They jump out again, until they find a wide one. Wide valleys often belong to networks that do better on new data. So the high rate in the middle is more than a way to save time. At the end, the rate falls to almost nothing, and the weights come to rest at the bottom.

This is what `OneCycleLR` in PyTorch does, with these numbers as defaults. Two mistakes are frequent with it. One calls it once per epoch instead of once per batch. Or the number of steps is not the true one: then the training ends in the middle of the descent, with a rate that is still high.

The steps are counted from 0, so the last one is `total_steps - 1`. Whoever divides by `total_steps` never quite reaches the end.

[Linear up and cosine down](dl-training-lr-warmup-cosine-decay) is the relative that is used for language models. There, the way up is short, a few percent of the steps, and only there to survive the beginning. The momentum stays as it is.

## Afterwards

<details>
<summary>What happens to learning rate and momentum in a one-cycle schedule?</summary>

The rate rises to a high peak and falls to almost nothing. The momentum does the opposite.

</details>

<details>
<summary>How long are the steps with learning rate $\eta$ and momentum $\beta$, if the gradient stays the same?</summary>

$\eta / (1 - \beta)$ times the gradient.

</details>

<details>
<summary>How often is the learning rate changed in this schedule?</summary>

After every batch, not after every epoch.

</details>
