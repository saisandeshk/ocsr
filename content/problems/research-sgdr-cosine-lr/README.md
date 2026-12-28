---
name: research-sgdr-cosine-lr
title: Start again, but not from the beginning (warm restarts, SGDR)
tags: [optimization, schedules, training]
difficulty: Intermediate
---

## Statement

A [cosine schedule](dl-training-lr-warmup-cosine-decay) ends in a good place, if you know beforehand how long you will train. In the middle of the run, there is nothing that could be used. *Warm restarts* let the rate fall to the bottom within a few steps, and then set it back to the top, while the weights stay as they are. The next cycle is longer. At the end of each one, there is a finished model.

Cycle $i$ has $T_i$ steps. The first has $T_0$, and each one has `Tmult` times as many as the one before. In a cycle, step $s = 0, 1, \dots, T_i - 1$ has the rate

$$\text{low} + \tfrac12\, (\text{high} - \text{low}) \left( 1 + \cos \frac{\pi s}{T_i} \right)$$

- `sgdr_lr(t, T0, Tmult, low, high)` returns the rate of step $t = 0, 1, 2, \dots$ of the whole training, as a `float`.
- `snapshots(w, grad, T0, Tmult, cycles, low, high)` trains with plain steps $w \leftarrow w - \text{rate} \cdot \text{grad}(w)$ and returns the weights at the end of each cycle, $(\text{cycles}, D)$. `w` is $(D,)$, and `grad` turns weights into their gradient.

### Example

A valley with waves on its floor has many minima, and the lowest is near $-0.5$. A thousand runs start at different places. The mean loss after 10, 30, 70 and 150 steps, first with restarts, then with one long cycle.

```python
def loss(x):
    return 0.05 * x**2 + 0.6 * np.sin(3 * x) + 0.6

def grad(x):
    return 0.1 * x + 1.8 * np.cos(3 * x)

print([round(sgdr_lr(t, 2, 2, 0.0, 1.0), 2) for t in range(7)])
starts = np.linspace(-9, 9, 1000)
ends = snapshots(starts, grad, 10, 2, 4, 0.0, 1.0)
print("restarts ", loss(ends).mean(axis=1).round(2))
x, long = starts, []
for t in range(150):
    x = x - sgdr_lr(t, 150, 1, 0.0, 1.0) * grad(x)
    if t + 1 in (10, 30, 70, 150):
        long.append(loss(x).mean())
print("one cycle", np.round(long, 2))
print("best of the four ends:", loss(ends).min(axis=0).mean().round(2))
```

```text output
[1.0, 0.5, 1.0, 0.85, 0.5, 0.15, 1.0]
restarts  [0.42 0.16 0.07 0.06]
one cycle [1.   0.89 0.58 0.04]
best of the four ends: 0.02
```

### Rules

- `T0` and `Tmult` are whole numbers from 1 on. With `Tmult=1`, all cycles have the same length.
- The rate is `high` at the first step of each cycle. It never quite reaches `low`, since the last step of a cycle is number $T_i - 1$.
- `snapshots` calls `grad` once for each step, and not again after the last cycle.
- `w` stays as it is.

### Hints

<details>
<summary>Hint 1: which cycle does a step belong to?</summary>

Take away the length of the first cycle, then that of the second, as long as something is left. How often does this loop run for a million steps, if the cycles double?

</details>

<details>
<summary>Hint 2: counting the steps in two loops</summary>

In `snapshots`, the outer loop goes through the cycles and the inner one through their steps. A counter for all steps lets you use the first function.

</details>

## Theory

### How long is the whole training?

After $n$ cycles, $T_0\, (1 + m + m^2 + \dots + m^{n-1})$ steps are done, with $m$ for `Tmult`. For $T_0 = 10$ and $m = 2$, the cycles end after 10, 30, 70, 150 and 310 steps. Each cycle is about as long as all before it together. So whenever you stop at the end of a cycle, half of all steps went into this last model. That is the price of being able to stop: at most twice as many steps as a single cycle of the right length would have needed.

### What a restart does

The high rate throws the weights out of their minimum if it is a narrow or a shallow one. In the example, a cycle ends somewhere in a valley of the wave, and the next one goes on from there and often finds a deeper one. Sometimes it finds a worse one. The last line shows what one gets by keeping all four ends and taking the best.

## Explanation

The loop that takes away the cycles is short, since their lengths grow. With `Tmult=1` it could be a remainder. There is also a formula with a logarithm for the number of the cycle. At the borders between two cycles, a rounding error in the logarithm picks the wrong one. Whole numbers do not have this trouble.

The weights at the ends of the cycles lie in different minima, and the networks make different mistakes. Their average is an ensemble for the price of a single training, called *snapshot ensemble*. In the paper, networks saved after 30, 70 and 150 epochs brought the error on CIFAR-10 from 4.03% down to 3.51%.

With a momentum, its velocity is usually kept over the restart. In PyTorch this is `CosineAnnealingWarmRestarts(optimizer, T_0, T_mult)`. Large language models are trained with one cycle, because the length of the training is known, and a restart costs time.

## Afterwards

<details>
<summary>What is started again in a warm restart, and what is not?</summary>

The learning rate goes back to its highest value. The weights stay where they are.

</details>

<details>
<summary>What is the use of restarts, if one does not know how long the training will be?</summary>

At the end of each cycle the rate is low and the weights are settled, so there is a usable model. A single long cycle has one only at its very end.

</details>

<details>
<summary>What can be done with the models from the ends of the cycles?</summary>

Average their predictions. They lie in different minima and make different mistakes, so the average is better than the last one alone.

</details>
