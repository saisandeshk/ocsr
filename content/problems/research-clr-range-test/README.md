---
name: research-clr-range-test
title: Find the learning rate in one short run
tags: [optimization, hyperparameters]
difficulty: Intermediate
---

## Statement

The learning rate matters more than any other setting, and trying twenty of them takes twenty runs. The *range test* needs a single short one: begin with a rate that is far too small, make it a bit larger after every step, and watch the loss. At first nothing happens, then the loss falls faster and faster, and at some point it explodes. A good rate lies well before the explosion.

Write `range_test(step, low, high, steps, smooth=0.8)`. `step(lr)` makes one training step with this rate and returns the loss, as a float.

1. The rates run from `low` to `high` in `steps` equal *factors*: $\text{lr}_i = \text{low} \cdot (\text{high}/\text{low})^{i/(\text{steps}-1)}$.
2. A single loss is noisy. So keep a smoothed one: $s_0 = \text{loss}_0$ and $s_i = \beta\, s_{i-1} + (1 - \beta)\, \text{loss}_i$, with $\beta$ = `smooth`.
3. Stop as soon as the loss is not finite, or $s_i$ is above 4 times the lowest smoothed loss so far. This last step does not count for the result.
4. Return the pair `(best, tried)`: `tried` is the list of the rates that count, and `best` is a tenth of the rate at which the smoothed loss was the lowest.

### Example

A linear model. Above a rate of about 0.7, its steps diverge.

```python
rng = np.random.default_rng(0)
X, w = rng.normal(size=(512, 10)), np.zeros(10)
y = X @ rng.normal(size=10) + rng.normal(0, 0.1, 512)

def step(lr):
    rows = rng.integers(512, size=32)
    error = X[rows] @ w - y[rows]
    w[:] -= lr * 2 * X[rows].T @ error / 32
    return float(np.mean(error**2))

best, tried = range_test(step, 1e-5, 10, 100)
print(f"{best:.2g}, stopped after {tried[-1]:.2g}")
```

```text output
0.11, stopped after 1.2
```

### Rules

- `step` is called once per rate, and not again after the stop.
- If the smoothed loss is lowest at several rates, the smallest of them counts.
- `steps` is at least 2, and the first step always counts.

### Hints

<details>
<summary>Hint 1: equal factors</summary>

`np.geomspace(low, high, steps)` gives rates that grow by the same factor each time.

</details>

<details>
<summary>Hint 2: what to keep</summary>

A list of the smoothed losses and a list of the rates are enough. `np.argmin` gives the place of the first lowest one.

</details>

## Theory

### Why factors and not amounts?

Good learning rates lie anywhere between 0.00001 and 10. In equal amounts, all but one of 100 steps would be above 0.1. On a logarithmic scale, each power of ten gets the same number of steps.

### Why not the rate with the lowest loss?

At the lowest point of the curve, the loss has stopped falling. There, the rate is already so large that a step does as much harm as good. A bit further, and it explodes. The fall is steepest at a rate that is several times smaller, and there each step brings the most. A tenth of the lowest point is a rule of thumb for this place. It also leaves some room, because a real training runs much longer than this test, and an accident would have more time to happen.

## Explanation

The test is one loop with a list. Two details decide whether it can be trusted. The smoothing has to be there, or a single lucky batch looks like the lowest point. And the stop has to be there, or the numbers after the explosion spoil everything, up to `inf`.

After the test, the weights are ruined. Start the real training from the saved beginning.

The result holds for this batch size, this optimizer and this regularization. Change one of them, and do the test again. It is a good first guess, and a small search around it is still worth the time.

## Afterwards

<details>
<summary>How does a learning rate range test go?</summary>

One short run in which the rate grows by a constant factor after each step, from much too small to much too large. One looks at which rate the loss is lowest and where it explodes, and takes about a tenth of that.

</details>

<details>
<summary>Why does one not take the rate at which the loss was lowest?</summary>

There, the loss has stopped falling: the steps are already almost too large. The best progress is made at a rate that is several times smaller, and a long run needs some room.

</details>
