---
name: dl-activation-prelu
title: "PReLU: a slope that is learned"
tags: [deep-learning, activations]
difficulty: Intermediate
---

## Statement

[Leaky ReLU](dl-activation-leaky-relu) leaves you to choose the slope on the left. PReLU learns it, like a weight, and often one for each channel. So its backward pass has two results: a gradient for the input, and one for the slopes. The second is the new part, because one slope is used in many places.

**Forward.** `prelu(x, alpha)` takes `x` of shape `(..., channels)` and returns the same shape:

$$y = \begin{cases} x & x > 0 \\ \alpha \cdot x & x \le 0 \end{cases}$$

`alpha` is either one number for all channels, or an array of shape `(channels,)`.

**Backward.** `prelu_backward(grad_output, x, alpha)` gets $\partial L / \partial y$ in the shape of `x`, and returns two gradients:

| result | shape |
| --- | --- |
| `grad_x` | that of `x` |
| `grad_alpha` | that of `alpha`: a number, or `(channels,)` |

### Example

Three examples with two channels. The slope of the first channel was used for -1 and for -4, and -5 is the sum of both.

```python
x = np.array([[-1.0, 2.0], [3.0, -2.0], [-4.0, 1.0]])
alpha = np.array([0.1, 0.5])
print(prelu(x, alpha))
grad_x, grad_alpha = prelu_backward(np.ones((3, 2)), x, alpha)
print(grad_x)
print(grad_alpha)
```

```text output
[[-0.1  2. ]
 [ 3.  -1. ]
 [-0.4  1. ]]
[[0.1 1. ]
 [1.  0.5]
 [0.1 1. ]]
[-5. -2.]
```

### Rules

- `x` may have any number of axes. The channels are always the last one.
- At exactly 0 the slope is the one on the left.
- Write it without a loop. Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: one place</summary>

Take a single input $x = -3$, so $y = -3\alpha$. By how much does $y$ change when $\alpha$ changes a little? And what is it for $x = 3$?

</details>

<details>
<summary>Hint 2: many places</summary>

First compute that for every element of `x`, multiplied by its `grad_output`. You get an array in the shape of `x`, but the gradient must have the shape of `alpha`. What happens to the gradients of all the places that used the same slope?

</details>

<details>
<summary>Hint 3: which axes go</summary>

With one slope per channel, all axes except the last go. With one slope for everything, all axes go. `np.sum` takes a tuple of axes, and you can count how many go from the number of axes of `x` and of `alpha`.

</details>

## Theory

### The gradient of something that is shared

Channel $c$ has one slope $\alpha_c$, and it is used for every example $i$. A small change of it moves all those outputs at once:

$$\frac{\partial L}{\partial \alpha_c} = \sum_{i} \frac{\partial L}{\partial y_{ic}} \cdot \frac{\partial y_{ic}}{\partial \alpha_c} = \sum_{i} g_{ic} \cdot \min(x_{ic}, 0)$$

The slope of $y$ in the direction of $\alpha$ is $x$ on the left and 0 on the right, which is $\min(x, 0)$.

In the forward pass, `alpha` was broadcast along the other axes. In the backward pass, the gradient is summed over exactly these axes. That is a general rule: where broadcasting copies on the way forward, the gradients are added on the way back.

## Explanation

Both gradients come from the same picture. For `grad_x`, the left side has the slope `alpha`. For `grad_alpha`, it has the slope `x`. The product $\alpha \cdot x$ has two factors, and each gets the other one as its slope.

`x.ndim - np.ndim(alpha)` counts the axes that broadcasting has added. For a number that is all of them, and for `(channels,)` all but the last. One line covers both cases.

Returning the unsummed array is the usual mistake. With one example per batch nothing seems wrong. With more, the update `alpha - lr * grad_alpha` broadcasts `alpha` to the shape of a whole batch, and no error is raised.

PyTorch starts the slopes at 0.25 and has the channels on the second axis, as images do. Exempt them from weight decay: pulling a slope toward 0 turns PReLU into ReLU.

## Afterwards

<details>
<summary>An array was broadcast in the forward pass. What does the backward pass do with its gradient?</summary>

It sums over the axes along which the array was copied, so that the gradient has the array's own shape again.

</details>

<details>
<summary>What is the gradient of PReLU for its slope, at a single place?</summary>

The gradient that comes in, times $\min(x, 0)$. Positive inputs say nothing about the slope on the left.

</details>

<details>
<summary>Why should the slopes of a PReLU be left out of weight decay?</summary>

Weight decay pulls parameters toward 0, and with a slope of 0 it is an ordinary ReLU.

</details>
