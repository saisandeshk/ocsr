---
name: dl-training-batchnorm
title: Two ways to normalize a batch
tags: [deep-learning, normalization]
difficulty: Intermediate
---

## Statement

While a network learns, every layer changes, and so the numbers that the next layer gets drift: today around 0, tomorrow around 30. *Batch normalization* puts an end to it. For each feature it subtracts the mean over the batch and divides by the standard deviation. Then two learned numbers, $\gamma$ and $\beta$, may set the scale and the middle as the network likes.

$$\hat{x} = \frac{x - \mu}{\sqrt{\sigma^2 + \varepsilon}}, \qquad y = \gamma \hat{x} + \beta$$

There is a catch. When the network is used, a single example may come in, and it has no batch. So during training one keeps a running mean of $\mu$ and $\sigma^2$, and uses these later. The layer does two different things in training and in use.

Write `batchnorm_forward(x, gamma, beta, running_mean, running_var, momentum=0.1, eps=1e-5, training=True)`. `x` has the shape $(N, D)$, the next four have $(D,)$. Return the triple `(y, running_mean, running_var)`.

- In training: normalize with the mean and the variance of the *batch*, where the variance divides by $N$. Then update both running numbers: $\text{running} \leftarrow (1 - m) \cdot \text{running} + m \cdot \text{batch}$. For this update, and only here, the variance of the batch divides by $N - 1$.
- In use: normalize with the running numbers and return them as they are.

### Example

In training the batch lies around 0. In use, a single example is measured by what was learned.

```python
x = np.array([[1.0, 10.0], [3.0, 30.0]])
one, zero = np.ones(2), np.zeros(2)
y, mean, var = batchnorm_forward(x, one, zero, zero, one)
print(y.round(3), mean, var)
print(batchnorm_forward(x[:1], one, zero, mean, var, training=False)[0].round(3))
```

```text output
[[-1. -1.]
 [ 1.  1.]] [0.2 2. ] [ 1.1 20.9]
[[0.763 1.75 ]]
```

### Rules

- Nothing that is passed in gets changed: return new arrays for the running numbers.
- In use, the result for an example does not depend on the others in the batch.

### Hints

<details>
<summary>Hint 1: which axis?</summary>

There is one mean for each of the $D$ features. Which axis has to disappear?

</details>

<details>
<summary>Hint 2: two variances</summary>

`x.var(axis=0)` divides by $N$. The other one is the same number times $\frac{N}{N - 1}$, or `ddof=1`.

</details>

<details>
<summary>Hint 3: what the two ways share</summary>

In both cases, a mean and a variance come into the same formula. If the `if` only decides which ones, the formula stands there once.

</details>

## Theory

### Why it helps

Without it, the first layers and the last ones have to agree all the time: if the numbers of an early layer grow, all later ones have to follow. The normalization uncouples them. Higher learning rates become possible, and the start matters less.

The mean of a batch is a guess, and with another batch it would be a little different. So each example is disturbed by its neighbors, a small noise that works against learning by heart. For small batches the noise becomes too large. With two examples per batch, the layer does harm. This is why transformers use [layer normalization](txf-block-layer-norm-forward), which takes the mean over the features of a single example and needs no batch.

### Why gamma and beta

Always having mean 0 and variance 1 would be a restriction. Before a sigmoid, for instance, everything would lie in its straight middle part. With $\gamma$ and $\beta$ the network can undo the normalization completely if that is better. But now two numbers say what the scale is, and not all the weights of the layers before.

## Explanation

The two variances come from the original paper and are what PyTorch does. For $N = 32$ they differ by 3%, and the difference only shows if one compares results digit by digit.

`momentum` is a misleading name: 0.1 means that the *new* batch counts for a tenth. In other programs it is the other way round, and the same setting has the value 0.9 there.

Forgetting `model.eval()` is the classic mistake with this layer. The predictions then depend on which examples happen to be in the batch together, and a single example gives 0 for every feature. If a model gives another answer for the same image each time, look here first.

## Afterwards

<details>
<summary>What does batch normalization do differently in training and in use?</summary>

In training it takes the mean and the variance of the batch, and keeps a running mean of them. In use it takes the running numbers.

</details>

<details>
<summary>A model gives different answers for the same image, depending on what else is in the batch. What was forgotten?</summary>

`model.eval()`. Batch normalization is still using the mean of the batch.

</details>

<details>
<summary>Why do transformers not use batch normalization?</summary>

It needs a batch that is large enough, and texts have different lengths. Layer normalization takes the mean over the features of one place and needs no neighbors.

</details>
