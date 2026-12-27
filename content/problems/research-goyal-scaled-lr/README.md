---
name: research-goyal-scaled-lr
title: Twice the batch, twice the step?
tags: [optimization, large-batches]
difficulty: Intermediate
---

## Statement

With four times as many GPUs, you can put four times as many rows into a batch. Then an epoch has only a quarter of the steps. If each step stays as long as before, the network gets only a quarter as far. A rule from 2017 says: multiply the learning rate by the same factor as the batch. With it, a network was trained on ImageNet in an hour instead of a day.

Why should this work, and when does it stop? Compare for a linear model with the loss $\frac1n \lVert Xw - y \rVert^2$:

- `small_steps(w, X, y, k, lr)`: cut the rows into `k` batches of the same size, in order, and make one step of gradient descent with the rate `lr` on each, one after the other.
- `one_large_step(w, X, y, k, lr)`: one step on all rows together, with the rate `k * lr`.

Both return the new weights. The gradient of a batch with $n$ rows is $\frac2n X^\top (Xw - y)$.

### Example

How far apart do the two end, compared to the way that they have gone?

```python
rng = np.random.default_rng(0)
X = rng.normal(size=(256, 5))
y = X @ np.arange(5.0) + rng.normal(size=256)
w = np.zeros(5)
for lr in (0.001, 0.01, 0.1):
    a, b = small_steps(w, X, y, 8, lr), one_large_step(w, X, y, 8, lr)
    print(lr, round(np.linalg.norm(a - b) / np.linalg.norm(a - w), 3))
```

```text output
0.001 0.008
0.01 0.079
0.1 1.037
```

For small steps, both arrive at the same place. For large ones, they do not.

### Rules

- The number of rows is a multiple of `k`.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: one step</summary>

Both functions make the same kind of step, once with one batch and once with another. Write the step as a function of its own.

</details>

<details>
<summary>Hint 2: where the gradient is taken</summary>

In the first function, each step starts from where the one before has ended. In the second one, all rows are looked at from the same place.

</details>

## Theory

### Why the rule holds for small steps

After $k$ small steps with the batches $B_1, \ldots, B_k$, the weights are

$$w - \eta \sum_{j=1}^{k} \nabla \ell_{B_j}(w_j)$$

where $w_j$ is where step $j$ begins. One large step with the rate $k\eta$ gives

$$w - k\eta \cdot \frac1k \sum_{j=1}^{k} \nabla \ell_{B_j}(w)$$

because the gradient of all rows is the mean of those of the batches. The two differ only in *where* the gradients are taken. As long as the weights hardly move within these $k$ steps, $\nabla \ell(w_j) \approx \nabla \ell(w)$, and the two are the same.

### When it breaks

The error grows with $\eta k$ times the curvature of the loss. So there are two situations in which one must not trust the rule:

- *At the start of the training*, where the gradients change quickly from step to step. That is why large batches need [a warmup](research-goyal-warmup).
- *With very large batches*, where $k\eta$ becomes so large that the steps no longer converge at all. For ImageNet, the end was at a batch of about 8,000.

## Explanation

Both functions share the inner step. The large step is `small_steps` with a single batch and $k$ times the rate, and the solution uses this.

For Adam, the rule is not the same. It divides by the size of the gradients, so its steps do not shrink with the noise in the same way, and many people take the root: twice the batch, $\sqrt2$ times the rate.

Do not forget the other side of it: whoever makes the batch *smaller* because the memory is not enough has to lower the learning rate too.

## Afterwards

<details>
<summary>What does the linear scaling rule say, and what is it based on?</summary>

A batch that is k times larger gets a learning rate that is k times larger. One large step then replaces k small ones, as long as the weights hardly change within these k steps.

</details>

<details>
<summary>When does the rule fail?</summary>

When the weights move a lot within the k steps, as at the start of a training, and when the learning rate becomes so large that the steps no longer converge.

</details>
