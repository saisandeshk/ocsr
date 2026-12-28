---
name: math-mini-batch-gradient-descent
title: How much does a batch know about the whole?
tags: [math, optimization, sgd, statistics]
difficulty: Advanced
---

## Statement

The gradient over all $N$ examples is exact and expensive. A *batch* of $B$ of them, drawn at random, gives a cheap guess. How far off is it? Four times the batch costs four times the work. What does one get for it?

This can be computed exactly. For a linear model with the weights $w$ and the squared error $(x_n \cdot w - y_n)^2$, the gradient of example $n$ is

$$g_n = 2\, (x_n \cdot w - y_n)\, x_n$$

and the full gradient is their mean $\bar g$. If the batch is drawn without putting anything back, the expected squared distance between the mean of the batch and $\bar g$ is

$$\frac{1}{B} \cdot \frac{N - B}{N - 1} \cdot \frac{1}{N} \sum_{n=1}^{N} \lVert g_n - \bar g \rVert^2$$

Write two functions. `X` is $(N, D)$, `y` is $(N,)$, `w` is $(D,)$.

`example_gradients(X, y, w)` returns all $g_n$, $(N, D)$.

`batch_error(X, y, w, size)` returns the *root* of the expected squared distance for batches of this size, as a `float`. That is the typical distance.

### Example

From 1 to 4 to 16 to 64, the batch gets four times as large each time, and the error is halved. The whole table has no error at all.

```python
rng = np.random.default_rng(0)
X = rng.normal(size=(10_000, 3))
y = X @ [1, -2, 0.5] + rng.normal(size=10_000)
w = np.zeros(3)
for size in (1, 4, 16, 64, 10_000):
    print(size, round(batch_error(X, y, w, size), 3))
```

```text output
1 9.764
4 4.882
16 2.439
64 1.217
10000 0.0
```

### Rules

- $N \ge 2$, and `size` lies between 1 and $N$.
- No loops in Python, and no random numbers: the result is exact.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: all examples at once</summary>

$x_n \cdot w - y_n$ is one number for each row. It has to be multiplied with the whole row. Which shape do the numbers need?

</details>

<details>
<summary>Hint 2: what is averaged over what?</summary>

$\lVert g_n - \bar g \rVert^2$ adds up over the $D$ entries of one gradient. The mean goes over the $N$ examples. Keep the two axes apart.

</details>

## Theory

### The mean of a batch

Let $V = \frac{1}{N} \sum_n \lVert g_n - \bar g \rVert^2$ be the spread of single gradients. If the $B$ examples were drawn independently, their errors would be independent, variances would add up, and the mean of $B$ of them would have the variance $V / B$.

Without putting back, they are not quite independent: what is drawn once cannot come again, so the batch covers the data better. To see by how much, note that the errors of *all* $N$ examples add up to zero. Hence the mean product of two different ones is $-\frac{V}{N - 1}$. The squared sum of $B$ of them has $B$ squares and $B(B-1)$ mixed products:

$$\frac{1}{B^2} \Big( B V - B(B - 1) \frac{V}{N - 1} \Big) = \frac{V}{B} \cdot \frac{N - B}{N - 1}$$

For $B = 1$ the second factor is 1, and for $B = N$ it is 0. For a batch that is small compared with the data, it plays no part.

## Explanation

The error falls with the *square root* of the batch size. So the first examples of a batch are worth the most. Going from 1 to 100 divides the error by 10, at 100 times the cost. The same work, spent on 100 small steps, usually brings one further. That is why nobody computes the full gradient.

Why then not a batch of 1? Because of the hardware. A GPU computes 64 examples in nearly the same time as one, since it works in parallel. One raises the batch until the memory or the parallel units are full.

If one makes the batch larger, the steps get more reliable, and one may take longer ones. A common rule multiplies the learning rate by the same factor as the batch, and [starts slowly](dl-training-lr-warmup-cosine-decay). It works up to some size, beyond which the noise is no longer what limits the steps.

At the start of training, $\bar g$ is large and even a small batch points the right way. Near the end, $\bar g$ goes to zero, and the noise does not. Then larger batches or [smaller rates](math-stochastic-gradient-descent) help.

## Afterwards

<details>
<summary>The batch gets four times as large. What happens to the error of its gradient?</summary>

It is halved. It falls with the square root of the batch size.

</details>

<details>
<summary>Why does one train with batches and neither with single examples nor with all data?</summary>

A GPU computes many examples in parallel, so a batch costs little more than one. And beyond some size, more examples bring too little for their cost.

</details>

<details>
<summary>Is the gradient of a random batch wrong on average?</summary>

No. Its expectation is the full gradient. Only the single batch is off.

</details>
