---
name: systems-distributed-data-parallelism-gradient-averaging
title: The mean of the means is not the mean
tags: [distributed-training, gradients]
difficulty: Intermediate
---

## Statement

Three GPUs share a batch. Each one computes the gradient of its own rows, they exchange the gradients, and all make the same step. It should be the step that a single GPU would have made with the whole batch. With equal shares, the plain mean of the three gradients does it. But 256 rows do not divide by three, and the last batch of an epoch is short. If one GPU has 86 rows and another one 2, their gradients must not count the same.

Write

- `shares(n, workers)`: a list of slices, one per worker, that cut `n` rows into neighboring parts. The sizes differ by at most one, and the larger parts come first.
- `local_step(w, X, y)`: what one worker sends to the others: the pair `(sum of the gradients of its rows, number of rows)`. The model is linear, and the loss of one row is $(x \cdot w - y)^2$.
- `combine(messages)`: from the list of all messages, the gradient of the *mean* loss over the whole batch.

### Example

```python
rng = np.random.default_rng(0)
X, y, w = rng.normal(size=(8, 2)), rng.normal(size=8), np.array([1.0, -1.0])
parts = shares(8, 3)
messages = [local_step(w, X[part], y[part]) for part in parts]
print(parts)
print(combine(messages).round(4), combine([local_step(w, X, y)]).round(4))
means = [total / rows for total, rows in messages]
print(np.mean(means, axis=0).round(4), "from the mean of the means")
```

```text output
[slice(0, 3, None), slice(3, 6, None), slice(6, 8, None)]
[ 1.4155 -0.2869] [ 1.4155 -0.2869]
[ 1.7503 -0.1496] from the mean of the means
```

### Rules

- There may be more workers than rows. Then the last ones have no rows, their slice is empty, and their message is a gradient of zeros and the number 0.
- The gradient has the shape of `w`. There is always at least one row in the whole batch.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: how large is each part?</summary>

`divmod(n, workers)` gives the size that everybody gets, and how many rows are left over. Who gets one of those?

</details>

<details>
<summary>Hint 2: sums can be added</summary>

The sum over all rows is the sum of the sums. Only at the very end, one divides, by the number of all rows.

</details>

## Theory

### Why sums and counts

With $B_k$ rows on worker $k$ and $B = \sum_k B_k$, the gradient of the mean loss is

$$g = \frac1B \sum_{\text{all rows}} \nabla\ell_i = \frac1B \sum_k \underbrace{\sum_{i \in k} \nabla \ell_i}_{G_k} = \sum_k \frac{B_k}{B} \cdot \frac{G_k}{B_k}$$

So the means of the workers have to be weighted with their shares $B_k/B$. The plain mean uses $1/K$ for each. That is right only if all shares are equal.

Whatever can be written as a sum over the rows can be computed in parts, by any number of workers, in any order. The [mean with its count](rl-incremental-mean-estimation) is the same idea.

### What the usual libraries do

PyTorch's `DistributedDataParallel` takes the plain mean of the gradients. So it relies on equal shares, and its sampler makes them equal: it repeats a few rows until the number divides, or drops the rest. For training, that is harmless. For a *measurement* on the validation rows, repeated rows change the result, and there one has to add up sums and counts by hand.

## Explanation

The same mistake waits in other places where a mean is taken in parts:

- *Gradient accumulation* with a short last part.
- *Language models*, where the loss is a mean over tokens and each GPU has another number of tokens that count. Here the plain mean is wrong in every single step.
- *A mean accuracy* over batches, when the last batch is short.

The answer is always the same: carry the sum and the count, and divide once at the end.

## Afterwards

<details>
<summary>When is the plain mean of the workers' gradients the gradient of the whole batch?</summary>

When all of them have the same number of rows. Otherwise each has to be weighted by its share, or one adds up sums and counts.

</details>

<details>
<summary>Why is the plain mean wrong for language models even if each GPU has the same number of texts?</summary>

The loss is a mean over tokens, and the texts have different lengths. What counts is the number of tokens on each GPU.

</details>
