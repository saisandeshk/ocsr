---
name: vision-modern-batchnorm
title: One mean for each map, and a layer that disappears (batch norm in a CNN)
tags: [deep-learning, computer-vision, normalization, efficiency]
difficulty: Intermediate
---

## Statement

[Batch normalization](dl-training-batchnorm) brings each feature to mean 0 and variance 1. In a network for pictures, the question is what "one feature" is. A filter does the same thing at every place, so all places of its map belong together, over all pictures of the batch. And after the training, when the means are fixed numbers, the layer can be removed without changing any result.

Write two functions. `gamma` and `beta`, $(C,)$, are the scale and the shift that are learned for each map.

- `batch_norm2d(x, gamma, beta, eps=1e-5)` is the layer during training. `x` is $(N, C, H, W)$. For each map $c$, let $\mu_c$ and $\sigma_c^2$ be the mean and the variance over all pictures and all places. Return the same shape, with

$$\text{out} = \gamma_c \cdot \frac{x - \mu_c}{\sqrt{\sigma_c^2 + \varepsilon}} + \beta_c$$

- `fold(kernel, bias, gamma, beta, mean, var, eps=1e-5)` removes the layer from a finished network. A convolution with `kernel`, $(C, C_\text{in}, k_H, k_W)$, and `bias`, $(C,)$, is followed by the layer with the stored `mean` and `var`, both $(C,)$. Return the pair of a new kernel and a new bias, so that the convolution alone gives the same result.

`conv2d_multi_filter(image, kernel)` is there for the example.

### Example

First, a batch of two pictures with two maps, one of them bright. Then a convolution with its normalization, against the folded one.

```python
x = np.array([[[[1.0, 3.0]], [[100.0, 100.0]]], [[[5.0, 7.0]], [[104.0, 104.0]]]])
print(batch_norm2d(x, np.ones(2), np.zeros(2)).round(2).tolist())
rng = np.random.default_rng(0)
image, kernel = rng.normal(size=(3, 6, 6)), rng.normal(size=(4, 3, 3, 3))
bias, gamma, beta, mean, var = rng.uniform(0.5, 2, size=(5, 4))
seen = conv2d_multi_filter(image, kernel) + bias[:, None, None]
normed = (seen - mean[:, None, None]) / np.sqrt(var[:, None, None] + 1e-5)
two = gamma[:, None, None] * normed + beta[:, None, None]
new_kernel, new_bias = fold(kernel, bias, gamma, beta, mean, var)
one = conv2d_multi_filter(image, new_kernel) + new_bias[:, None, None]
print("the same result:", np.allclose(one, two, atol=1e-12))
```

```text output
[[[[-1.34, -0.45]], [[-1.0, -1.0]]], [[[0.45, 1.34]], [[1.0, 1.0]]]]
the same result: True
```

### Rules

- The variance is the mean of the squared distances, divided by the number of values and not by one less.
- `batch_norm2d` works for one picture as well, as long as it has more than one place.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: which axes belong together?</summary>

One number is left for each map. So the mean goes over all axes but the second: `axis=(0, 2, 3)`. With `keepdims=True`, it can be subtracted directly.

</details>

<details>
<summary>Hint 2: put one formula into the other</summary>

Let $a = \gamma / \sqrt{\sigma^2 + \varepsilon}$. The two layers give $a \cdot (K \ast x + b - \mu) + \beta$. Which part of this multiplies the picture, and which is a constant?

</details>

## Explanation

Suppose one normalized every place on its own, as if each pixel of a map were a feature. Then a filter would behave differently at the left and at the right, and the network would no longer treat a moved picture as the same picture. With one mean and one variance for each map, it does. There is a gain on the side: a batch of 32 pictures with maps of 56 by 56 gives 100,352 values for each mean, so it is a calm estimate even for small batches.

The folding works because both layers are linear once the statistics are fixed. The kernel becomes $a \cdot K$ and the bias $a (b - \mu) + \beta$. One layer less has to be computed and stored, and nothing is lost but the rounding. Programs that prepare a network for a phone do this as one of the first steps. During training it is not possible, since $\mu$ and $\sigma$ then depend on the batch.

The formula also shows why convolutions in front of a batch norm usually have no bias. A bias $b$ moves $\mu$ by the same amount and drops out, and $\beta$ does its work.

If the batch is very small, one or two large pictures, even a mean over all places is shaky. Then one [normalizes each picture on its own](dl-training-group-norm).

## Afterwards

<details>
<summary>Over what does batch norm take the mean in a network for pictures?</summary>

Over all pictures of the batch and all places, separately for each map. So there are $C$ means and $C$ variances.

</details>

<details>
<summary>Why can the layer be removed after training, but not before?</summary>

With fixed means and variances it only scales and shifts each map, and that can be put into the weights and the bias of the convolution. During training, the means depend on the batch.

</details>

<details>
<summary>Why do convolutions in front of a batch norm have no bias?</summary>

The normalization subtracts the mean, and a constant that was added before goes away with it. The shift $\beta$ takes over its role.

</details>
