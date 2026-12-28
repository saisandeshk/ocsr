---
name: lm-critical-batch-size
title: When does a larger batch stop paying?
tags: [optimization, large-batches]
difficulty: Advanced
---

## Statement

The gradient of a batch is a mean over its rows, so it is an estimate, and it has noise. A larger batch has less noise and gives a better step. But once the noise is smaller than the signal, more rows add nothing: 1,000 people who all point north do not show the way any better than 100 of them. The batch size at which signal and noise are equal is called the *critical* one. Below it, twice the batch saves almost half of the steps. Above it, twice the batch costs twice the work for almost nothing.

Let $g_1, \ldots, g_n$ be the gradients of single rows, with the true mean $\mu$ and the covariance $\Sigma$. The noise in a mean of $B$ rows has the squared length $\text{tr}(\Sigma)/B$, and the signal $\lVert\mu\rVert^2$. They are equal at

$$B^* = \frac{\text{tr}(\Sigma)}{\lVert \mu \rVert^2}$$

Write

- `critical_batch(grads)`: an estimate of $B^*$ from a table of $n$ gradients, shape $(n, D)$.
- `steps_needed(batch, critical, least)`: how many steps a training takes with this batch size, by the usual model $\text{least} \cdot (1 + B^*/B)$. `least` is the number for an infinitely large batch.

For the estimate, let $T$ be the sum over all $D$ columns of the variance (divided by $n - 1$), and $\bar g$ the mean gradient. The length of $\bar g$ contains noise too: on average, $\lVert\bar g\rVert^2$ is $\lVert\mu\rVert^2 + \text{tr}(\Sigma)/n$. So use $\lVert\bar g\rVert^2 - T/n$ for the signal.

### Example

The true value is 400, in 1,000 dimensions.

```python
rng = np.random.default_rng(0)
grads = 0.05 + rng.normal(size=(200, 1000))
print(round(critical_batch(grads)))
T, mean = grads.var(axis=0, ddof=1).sum(), grads.mean(axis=0)
print(round(T / (mean @ mean)), "without the correction")
print([round(steps_needed(b, 400, 1000)) for b in (40, 400, 4000)])
```

```text output
418
135 without the correction
[11000, 2000, 1100]
```

### Rules

- If the corrected signal is 0 or negative, the noise has swallowed it, and the critical batch is larger than one can see from $n$ rows: return `math.inf`.
- If the gradients do not differ at all, the answer is 0.
- $n$ is at least 2. The result is a float, and `grads` is not changed.

### Hints

<details>
<summary>Hint 1: the trace without the matrix</summary>

The covariance matrix of a million weights has $10^{12}$ entries. Its trace is the sum of its diagonal, and there stand the variances of the columns.

</details>

<details>
<summary>Hint 2: two special cases</summary>

Look at the noise first. If it is 0, you are done. Then compute the signal, and see whether it is positive.

</details>

## Theory

### Why the length of the mean is too large

Let $\bar g = \mu + e$ with a noise $e$ that is 0 on average. Then $E\lVert\bar g\rVert^2 = \lVert\mu\rVert^2 + E\lVert e\rVert^2$, because the mixed part vanishes. In each single direction, the noise is tiny. In a million directions, it adds up, and with few rows it is larger than the signal. In the example, the plain formula is off by a factor of three.

### What the model of the steps says

$$S(B) = S_{\min}\left(1 + \frac{B^*}{B}\right)$$

- $B \ll B^*$: $S \approx S_{\min} B^*/B$. Twice the batch, half the steps. The number of rows that are read stays the same, and with twice the machines, one is done in half the time.
- $B = B^*$: twice the least number of steps, and twice the least number of rows. A good compromise.
- $B \gg B^*$: $S \approx S_{\min}$. More rows per step buy nothing.

The critical batch grows during a training, since the gradient itself becomes smaller and the noise does not. That is why large models begin with small batches and enlarge them later.

## Explanation

The estimate needs the gradients of single rows. If they are not at hand, the gradients of several small batches do as well: the variance between batches of $b$ rows, times $b$, is the variance of single rows. In data-parallel training, each GPU has such a gradient anyway.

Measured values: about a hundred for simple pictures of digits, thousands for ImageNet, and up to millions for large games and language models. The harder the task, the larger the batch that pays.

It is an estimate from noisy numbers. Take the mean of the numerator and of the denominator over many steps before you divide, and look at the order of magnitude.

## Afterwards

<details>
<summary>What is the critical batch size?</summary>

The size at which the noise of the mean gradient is as large as the gradient itself: the sum of the variances by the squared length of the true gradient. Above it, larger batches hardly save any steps.

</details>

<details>
<summary>Why is the squared length of a measured mean gradient too large?</summary>

It contains the noise as well. The noise is 0 on average, but its square is not, and it adds up over all directions. One subtracts the variance divided by the number of rows.

</details>
