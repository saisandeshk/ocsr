---
name: txf-block-layer-norm-forward
title: "Layer norm: every position by itself"
tags: [transformers, normalization]
difficulty: Beginner
---

## Statement

In a deep network the numbers drift: a few layers later they are ten times as large, or all shifted to one side, and the next layer gets something it has not learned with. Layer norm puts every vector back in order before a layer uses it. It looks at one position of one text at a time, so the result does not depend on the other words or on the rest of the batch.

Write `layer_norm_forward(x, gamma, beta, eps=1e-5)`. `x` has the shape `(..., d)`. For each vector of `d` numbers, take its mean $\mu$ and its variance $\sigma^2$, and compute

$$y = \gamma \cdot \frac{x - \mu}{\sqrt{\sigma^2 + \varepsilon}} + \beta$$

`gamma` and `beta` have the shape `(d,)` and are learned. They let the network choose another size and another middle for each of the `d` numbers. The result has the shape of `x`.

### Example

The second vector is ten times the first, and both come out the same. Then every number gets a size and a middle of its own.

```python
x = np.array([[1.0, 2, 3, 4], [10, 20, 30, 40]])
print(layer_norm_forward(x, np.ones(4), np.zeros(4)).round(3))
gamma, beta = np.array([1.0, 1, 1, 0]), np.array([0.0, 0, 0, 7])
print(layer_norm_forward(x, gamma, beta).round(3))
```

```text output
[[-1.342 -0.447  0.447  1.342]
 [-1.342 -0.447  0.447  1.342]]
[[-1.342 -0.447  0.447  7.   ]
 [-1.342 -0.447  0.447  7.   ]]
```

### Rules

- Mean and variance run over the last axis alone. There may be any number of axes before it.
- The variance is the mean of the squared distances, divided by `d` and not by `d - 1`.
- A vector whose numbers are all equal gives `beta`, and no `nan`.
- `x` stays as it was.

### Hints

<details>
<summary>Hint 1: which numbers belong together</summary>

For `x` of shape `(8, 12, 64)`, how many means are there? What shape should the array of means have, so that you can subtract it from `x`?

</details>

<details>
<summary>Hint 2: an axis that stays</summary>

`x.mean(axis=-1)` takes the last axis away. One argument keeps it with length 1.

</details>

<details>
<summary>Hint 3: where epsilon goes</summary>

It stands under the square root. What is the denominator for a vector whose variance is 0?

</details>

## Explanation

`keepdims=True` keeps the mean and the variance at `(..., 1)`, so each vector is shifted and divided by its own numbers. Without it, a square `x` broadcasts along the wrong axis and raises no error.

`x.var` divides by `d` unless you pass `ddof=1`. PyTorch's `torch.var` divides by `d - 1` unless you tell it otherwise, and its `LayerNorm` divides by `d`. If your numbers differ from another program in the third digit, look here first.

Batch norm takes the mean over the examples, for each feature. For texts that fits badly: the lengths differ, and a model that writes one word at a time has no batch to take a mean of. Layer norm computes the same while training and while writing, and needs no running averages.

With `gamma` and `beta` the network can undo the normalization, so it loses nothing it might need. They start at 1 and 0.

## Afterwards

<details>
<summary>Over which numbers does layer norm take its mean?</summary>

Over the `d` numbers of one position in one text. Other positions and other texts do not matter.

</details>

<details>
<summary>Why do transformers use layer norm and not batch norm?</summary>

It does not depend on the batch or on the length of the texts, and it is the same while training and while writing one word at a time.

</details>

<details>
<summary>What is epsilon for, and where does it stand?</summary>

Under the square root, beside the variance. It keeps the denominator above 0 when all numbers of a vector are equal.

</details>
