---
name: dl-training-dropout
title: Dropout that keeps the average
tags: [deep-learning, layers, regularization]
difficulty: Beginner
---

## Statement

Dropout sets some of the numbers to 0 at random in every training step, so that no unit can rely on another one being there. When the finished model is used, nothing is dropped. But then the next layer gets larger sums than it ever saw in training. The remedy is to scale up what is kept, already during training.

Write three functions. `p` is the probability that a number is dropped.

**The mask.** `dropout_mask(rng, shape, p)` returns a boolean array of this shape. Each element is `False` with probability `p`, and all of them are drawn independently.

**Forward.** `dropout_forward(x, mask, p)` returns

$$y = \begin{cases} x / (1 - p) & \text{where the mask is true} \\ 0 & \text{elsewhere} \end{cases}$$

**Backward.** `dropout_backward(grad_output, mask, p)` gets $\partial L / \partial y$ and the same mask, and returns $\partial L / \partial x$.

`x`, `mask` and `grad_output` have the same shape.

### Example

A fifth is dropped, so what is kept is divided by 0.8. Over many draws the mean of each element is `x` itself.

```python
x = np.array([4.0, 8.0, 12.0])
print(dropout_forward(x, np.array([True, False, True]), p=0.2))

rng = np.random.default_rng(0)
many = np.tile(x, (20000, 1))
y = dropout_forward(many, dropout_mask(rng, many.shape, 0.2), 0.2)
print(y.mean(axis=0).round(1))
```

```text output
[ 5.  0. 15.]
[ 4.  8. 12.]
```

### Rules

- `p` is at least 0 and below 1. With `p = 0` everything is kept, always.
- All random numbers come from `rng`, a NumPy generator.
- A mask may also come as an array of the numbers 1 and 0.
- `float32` stays `float32`. Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: a coin with any odds</summary>

`rng.random(shape)` returns numbers that are spread evenly from 0 up to 1. Which part of them lies below 0.2?

</details>

<details>
<summary>Hint 2: how often it is kept</summary>

An element is kept with probability $1 - p$, and is 0 otherwise. What is the mean of $y$ over many draws if you do not scale? What do you have to divide by?

</details>

<details>
<summary>Hint 3: the way back</summary>

With the mask fixed, every output is its input times a constant: either $1/(1-p)$ or 0. What is the slope of such a function?

</details>

## Theory

### Why the average is right

An element is kept with probability $1 - p$. Its mean over all masks is

$$\mathbb{E}[y] = (1 - p) \cdot \frac{x}{1 - p} + p \cdot 0 = x$$

The next layer adds up many such numbers, so on average it gets the same sum with dropout as without. That is why the layer can be left out afterwards, with no correction.

The mean stays, and the spread grows: $\mathbb{E}[y^2] = x^2 / (1 - p)$. With $p = 0.5$ the mean square doubles. A layer that learns a variance, such as batch normalization, therefore sees other statistics in training than in use when dropout stands in front of it.

## Explanation

The mask is drawn once and used twice. If the backward pass drew its own, gradients would arrive at units that were switched off.

`rng.random` can return 0 but never 1. With `>= p`, a `p` of 0 keeps everything, and no special case is needed.

A boolean mask does not change the type of `x`. A mask of `float64` ones would turn a `float32` network into `float64` from this layer on.

PyTorch has the mask inside: `torch.nn.Dropout(0.1)` drops a tenth. After `model.eval()` it passes everything on unchanged. In the first papers it was the other way round, with no scaling in training and a factor of $1 - p$ in use. Today's form is known as inverted dropout.

## Afterwards

<details>
<summary>Does `torch.nn.Dropout(0.1)` drop a tenth, or keep a tenth?</summary>

It drops a tenth. The number is the probability of being dropped.

</details>

<details>
<summary>Why are the numbers that are kept divided by $1 - p$?</summary>

So that the mean of each element stays what it is without dropout. The next layer then gets sums of the same size in training and in use.

</details>

<details>
<summary>What goes wrong if you forget `model.eval()` before you measure a model with dropout?</summary>

Numbers are still dropped at random. The results are worse than the model is, and differ from run to run.

</details>
