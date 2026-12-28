---
name: research-sgdr-cycle-position
title: Warm restarts, and when to stop
tags: [learning-rate, optimization]
difficulty: Beginner
---

## Statement

A learning rate that falls along a [cosine](dl-training-lr-warmup-cosine-decay) needs to know in advance how long the training takes. Warm restarts avoid this: the rate falls to the lowest value, jumps back to the highest, and falls again, each time more slowly. At the end of every cycle there is a finished model, and you can stop there or go on.

```text
rate
 |ooo     ooooo           ooooooooo
 |   o         oo                  oooo
 |               o                     ooo
 |    o           oo                      oooo
 |     o            oo                        oooo
 |      oo            oooo                        oooooooo
 +-------+---------------+-------------------------------+
  0       10              30                              70  step
```

The first cycle takes `T0` steps, and each further one `Tmult` times as many as the one before. Here `T0` is 10 and `Tmult` is 2.

- `sgdr_position(t, T0, Tmult)` returns the pair `(t_cur, T_i)`: how many steps ago the current cycle began, and how long it is.
- `restart_lr(t, T0, Tmult, lr_max, lr_min=0.0)` returns the rate at step `t`:

$$\eta_{\min} + \frac{\eta_{\max} - \eta_{\min}}{2} \left(1 + \cos \frac{\pi\, t_{cur}}{T_i}\right)$$

- `steps_to_run(budget, T0, Tmult)`: you can afford `budget` steps. Return the largest number of steps, at most `budget`, with which the training ends at the end of a cycle.

### Example

At step 10 a new cycle begins with the highest rate. With 100 steps, it is best to stop after 70: at step 100, the rate would be high again.

```python
print([sgdr_position(t, 10, 2) for t in (0, 9, 10, 29, 30, 100)])
print([round(restart_lr(t, 10, 2, 0.1), 4) for t in (0, 5, 9, 10, 29, 100)])
print(steps_to_run(100, 10, 2))
```

```text output
[(0, 10), (9, 10), (0, 20), (19, 20), (0, 40), (30, 80)]
[0.1, 0.05, 0.0024, 0.1, 0.0006, 0.0691]
70
```

### Rules

- `t`, `T0`, `Tmult` and `budget` are integers, and so are the results of the first and the last function. `T0` and `Tmult` are at least 1.
- The last step of a cycle has the number `T_i - 1` in it. The step after it already belongs to the next one.
- If the budget is not enough for the first cycle, `steps_to_run` returns 0.

### Hints

<details>
<summary>Hint 1: walk through the cycles</summary>

If the first cycle is over at step `t`, how many steps have gone by since? The question is then the same one again, with a longer cycle.

</details>

<details>
<summary>Hint 2: which steps are too many</summary>

Ask where the training would stand after `budget` steps. What does the first number of the position tell you?

</details>

## Explanation

The loop takes one finished cycle after the other off `t`. If the cycles grow, there are only a few: with `Tmult` 2 and `T0` 10, a million steps are 16 rounds. For `Tmult` 1, all cycles are equally long, and `divmod` would do it in one step.

`steps_to_run` needs no loop of its own. The position says how many steps the current cycle has already used, and these are the ones to leave out.

Those last steps would not only be wasted. The rate jumps up at a restart, and the loss with it. After 100 steps in the example, the rate is at 0.069 of 0.1, and the model is usually worse than the one from step 70. If all of the budget is to be used, choose `T0` to fit: with `Tmult` 2 and three cycles, it is a seventh of the budget.

What are the jumps good for? The original paper found that the restarts reach a good loss sooner, and that the models at the ends of the cycles differ enough to be [combined](problem-88-blended-prediction): several models for the price of one training. For language models, one long fall is more common, since there the length is planned in advance.

In PyTorch it is `CosineAnnealingWarmRestarts(optimizer, T_0, T_mult)`. It too lets you stop at any step, and does not warn you when it is a bad one.

## Afterwards

<details>
<summary>What is a warm restart of the learning rate?</summary>

The rate falls to its lowest value and then jumps back to the highest. The weights stay as they are.

</details>

<details>
<summary>When should a training with warm restarts end?</summary>

At the end of a cycle, when the rate is lowest. Shortly after a restart, the model is usually worse than before.

</details>
