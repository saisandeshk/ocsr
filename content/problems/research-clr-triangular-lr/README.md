---
name: research-clr-triangular-lr
title: Up and down again, and measured at the bottom (cyclical learning rates)
tags: [optimization, schedules, training]
difficulty: Beginner
---

## Statement

A large learning rate gets far, and then trembles around the goal. A small one hits the goal, and takes forever to get there. A *cyclical* schedule does not choose. It runs from a low rate up to a high one and back, in straight lines, again and again.

`step` is the length of half a cycle: so many iterations up, and as many down. Iteration 0 has the low rate.

```text
max_lr            o                              shrink = 0.5
                o   o
              o       o           o
            o           o     o       o
base      o               o               o   ...
          0      step   2 step          4 step
```

Write `triangular_lr(it, base, max_lr, step, shrink=1.0)`. `it` is the number of an iteration, or an array of them of any shape, and the result is the rate for each. In cycle number $c$, counted from 0, the peak lies at

$$\text{base} + (\text{max\_lr} - \text{base}) \cdot \text{shrink}^{\,c}$$

### Example

A valley with 20 directions of different steepness, and noise in every gradient. For this problem, the expected loss after each iteration can be computed exactly. The rates change over 400 iterations in cycles of 100.

```python
print(triangular_lr(np.arange(13), 1.0, 4.0, 3))

steep, t = np.geomspace(0.2, 20, 20), np.arange(400)
schedules = {
    "always 0.002": np.full(400, 0.002),
    "always 0.05": np.full(400, 0.05),
    "cycles": triangular_lr(t, 0.002, 0.05, 50),
    "cycles, lower each time": triangular_lr(t, 0.002, 0.05, 50, 0.5),
}
print("iteration" + 16 * " ", *(f"{i:5}" for i in range(50, 401, 50)))
for name, rates in schedules.items():
    square, losses = np.ones(20), []
    for lr in rates:
        square = (1 - lr * steep)**2 * square + lr**2
        losses.append(0.5 * (steep * square).sum())
    print(f"{name:25}", *(f"{x:5.2f}" for x in losses[49::50]))
```

```text output
[1. 2. 3. 4. 3. 2. 1. 2. 3. 4. 3. 2. 1.]
iteration                    50   100   150   200   250   300   350   400
always 0.002               9.77  4.78  3.09  2.24  1.73  1.40  1.16  0.98
always 0.05                0.44  0.32  0.30  0.29  0.29  0.29  0.29  0.29
cycles                     0.74  0.25  0.31  0.13  0.27  0.11  0.26  0.10
cycles, lower each time    0.74  0.25  0.22  0.13  0.12  0.09  0.08  0.07
```

At iterations 100, 200, 300 and 400 a cycle ends. There the loss is lower than with either of the two fixed rates, and in between it is not.

### Rules

- Iteration $2 \cdot \text{step}$ begins the next cycle and has the rate `base` again.
- `it` holds whole numbers from 0 on, `step` is a whole number from 1 on. An array gives an array of the same shape.
- No loops, and `it` is not changed.

### Hints

<details>
<summary>Hint 1: where in the cycle?</summary>

Whole-number division and remainder by $2 \cdot \text{step}$ give the number of the cycle and the place within it.

</details>

<details>
<summary>Hint 2: a tent from an absolute value</summary>

Let $x$ be the distance of the place from the middle of the cycle, in units of `step`. It is 1 at both ends and 0 in the middle. What does $1 - |x|$ look like?

</details>

## Theory

### Fast and exact, one after the other

In a direction with the steepness $a$, one iteration with the rate $\eta$ turns the expected squared distance $s$ into

$$(1 - \eta a)^2 s + \eta^2$$

The first part is progress, and a larger rate makes it faster. The second is the noise of the batch, and it grows with the square of the rate. With a fixed rate, $s$ falls until both balance. For small $\eta a$, this is at $s \approx \frac{\eta}{2a}$: the level that is left is in proportion to the rate.

In a cycle, the high rates cover the distance, also in the flat directions. Then the falling rates take the trembling out again. At the end of the cycle one has both.

### When to look

So the model is at its best when the rate is lowest. Whoever measures or saves it in the middle of a cycle sees the worst of it, and may believe that the schedule is bad. A training with cycles should end with one, and its number of iterations should be a multiple of $2 \cdot \text{step}$.

## Explanation

The remainder does all the work, and since it works on arrays, a whole schedule can be computed and drawn with one call. The usual mistake is a `step` that is taken for the whole cycle. Then everything is twice as fast.

The paper takes a `step` of 2 to 10 epochs. It found the two rates with [the range test](research-clr-range-test). On CIFAR-10, a network got to 81.4% in 25,000 iterations with cycles that shrink, and needed 70,000 with the usual schedule.

`torch.optim.lr_scheduler.CyclicLR` has both forms under the names `triangular` and `triangular2`. Today, most people use a single cycle for the whole training: [one-cycle](dl-training-onecyclelr) by the same author, or [warmup and cosine](dl-training-lr-warmup-cosine-decay). [Warm restarts](research-sgdr-cosine-lr) leave out the way up, and jump.

## Afterwards

<details>
<summary>What does a cyclical learning rate do?</summary>

It rises from a low rate to a high one and falls back, in straight lines, many times during a training.

</details>

<details>
<summary>At which moment of a cycle should the model be measured or saved?</summary>

At its end, when the rate is lowest. In the middle, the high rate makes the weights tremble, and the loss is higher.

</details>

<details>
<summary>What does a fixed learning rate leave behind, if the gradients are noisy?</summary>

A trembling around the minimum. The loss that stays is about in proportion to the rate.

</details>
