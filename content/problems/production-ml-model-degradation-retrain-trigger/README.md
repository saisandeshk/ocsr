---
name: production-ml-model-degradation-retrain-trigger
title: When does a new training pay?
tags: [monitoring, cost]
difficulty: Beginner
---

## Statement

A model gets worse with age. Each day, the world moves a little away from what it has learned, and its mistakes cost more. A new training puts it right, and costs money too: the machines, the tests, the people. Train every day, and you pay for trainings. Train once a year, and you pay for mistakes. Somewhere in between lies the cheapest interval.

`loss[a]` says what a model of the age of $a$ days costs per day, compared to a fresh one: `loss[0]` for the day right after the training, `loss[1]` for the next one, and so on. If you train every $T$ days for the price `training`, the mean cost per day is

$$c(T) = \frac{\text{training} + \text{loss}_0 + \text{loss}_1 + \cdots + \text{loss}_{T-1}}{T}$$

Write

- `daily_cost(loss, training)`: the array of $c(T)$ for $T = 1, 2, \ldots, N$, where $N$ is the length of `loss`.
- `best_interval(loss, training)`: the cheapest $T$ as an `int`, and the smallest one if several are equally cheap.

### Example

The loss grows by 10 euros with each day of age.

```python
loss = 10.0 * np.arange(60)
print([best_interval(loss, training) for training in (20, 500, 2000)])
print(daily_cost(loss, 500)[[0, 4, 9, 29]].round(1))
```

```text output
[2, 10, 20]
[500.  120.   95.  161.7]
```

A training that is four times as expensive is worth it half as often.

### Rules

- `loss` is a float array with at least one entry. No loop.
- If training costs nothing, the answer still comes from the formula.
- `loss` is not changed.

### Hints

<details>
<summary>Hint 1: all intervals at once</summary>

The sum for $T + 1$ is the one for $T$ plus one more number. Which function of NumPy gives all these sums?

</details>

<details>
<summary>Hint 2: position and interval</summary>

The first entry of the result stands for $T = 1$, not for 0.

</details>

## Theory

### A rule for a loss that grows evenly

If the loss grows by $g$ with each day, the sum of the first $T$ days is about $g T^2 / 2$, so

$$c(T) \approx \frac{K}{T} + \frac{g T}{2}$$

for the price $K$ of a training. The first part falls and the second rises. The derivative is 0 at

$$T^* = \sqrt{\frac{2K}{g}}$$

For $K = 500$ and $g = 10$, that is 10 days, as in the example. Because of the root, a training that costs four times as much is done half as often, and a small error in $K$ or $g$ hardly matters. At the same minimum sit the ideal order size of a shop and the ideal time between two checkpoints of a long run.

### Where the curve comes from

From a replay: train a model on old data, let it predict the days after that, and measure its error by age. Repeat it for several starting days and take the mean. If the curve is flat, training more often gains nothing, whatever the calendar says.

## Explanation

`np.cumsum` gives all sums, and `np.argmin` the position of the first smallest one. The `+ 1` turns the position into an interval.

An interval is the simplest rule. It works if the world moves evenly. If it moves in jumps, such as a new tariff or a new sensor, one trains when [an alarm](production-ml-concept-drift-sliding-window) goes off, and keeps a long interval as a safety net.

Not every new training makes the model better. Before the new one goes live, it has to beat the old one on the newest data.

## Afterwards

<details>
<summary>Which two costs does the interval between two trainings balance?</summary>

The price of a training, which is shared by more days if the interval is long, and the mistakes of a model that gets older.

</details>

<details>
<summary>A training becomes four times as expensive, and the loss grows evenly with age. How does the best interval change?</summary>

It doubles. It grows with the square root of the price: $\sqrt{2K/g}$.

</details>
