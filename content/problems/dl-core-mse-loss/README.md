---
name: dl-core-mse-loss
title: The squared error, and what a mean does to it
tags: [deep-learning, losses]
difficulty: Beginner
---

## Statement

A network that predicts a number is told how wrong it is by the square of the difference. An error of 2 counts four times as much as an error of 1, and the sign does not matter.

$$\ell_i = (x_i - t_i)^2$$

What becomes of the many $\ell_i$ of a batch is a choice, and it is called the reduction: their mean, their sum, or all of them as they are. The gradient depends on that choice, and this is where mistakes happen.

- `mse_loss_forward(input, target, reduction="mean")` returns the loss: a number for `"mean"` and `"sum"`, an array of the shape of `input` for `"none"`.
- `mse_loss_backward(input, target, reduction="mean", grad_output=1.0)` returns the gradient for `input`, in its shape. `grad_output` is the gradient that comes from whatever used the loss. For `"none"` it may have one number for every element.

`input` and `target` have the same shape.

### Example

Three predictions, off by 1, 0 and -2. The gradient points away from the target: if you go against it, the first one shrinks and the last one grows.

```python
x, t = np.array([3.0, 5.0, 0.0]), np.array([2.0, 5.0, 2.0])
print(mse_loss_forward(x, t, "none"), mse_loss_forward(x, t, "sum"))
print(mse_loss_backward(x, t, "sum"))
print(mse_loss_backward(x, t).round(2))
```

```text output
[1. 0. 4.] 5.0
[ 2.  0. -4.]
[ 0.67  0.   -1.33]
```

### Rules

- The mean is over all elements, not over the items. For an array of shape `(4, 3)` it is a division by 12.
- The backward pass divides exactly where the forward pass did.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: one element</summary>

What is the slope of $(x - t)^2$ for $x$? Which sign does it have when the prediction is too large?

</details>

<details>
<summary>Hint 2: with a mean</summary>

$L = \frac{1}{N} \sum_i \ell_i$. If only $\ell_3$ changes by a little, by how much does $L$ change?

</details>

<details>
<summary>Hint 3: the gradient from above</summary>

The chain rule multiplies the slope by `grad_output`. That works for a number and for an array of the same shape.

</details>

## Theory

### What the mean is good for

With a sum, a batch of 64 has a gradient about twice as long as a batch of 32, and the learning rate that suited one is too large for the other. The mean keeps the length about the same. The learning rate then need not change with the batch, at least not for this reason.

The price is that each element gets only a small part. For images of 3 × 256 × 256 numbers and a mean over all of them, a single element has a gradient of about $2 \cdot \text{error} / 200{,}000$. Some models therefore sum over the pixels and take the mean over the items only.

## Explanation

`squared.mean()` divides by `input.size`, so the gradient does too. Dividing by `len(input)` gives the same for one axis and something else for two, and all tests with a flat array pass.

There is no division for `"none"`: each element is a loss of its own, and `grad_output` says how much each of them counts.

One thing the function does not check, and neither does NumPy: `input` of shape `(8, 1)` and `target` of shape `(8,)` are broadcast to `(8, 8)`. Every prediction is then compared with every target, the loss is a number, and the network learns to predict the mean. PyTorch gives a warning for it, "Using a target size that is different to the input size".

## Afterwards

<details>
<summary>You double the batch. What happens to the gradient of the weights with a mean, and with a sum?</summary>

With a mean its length stays about the same. With a sum it becomes about twice as long, as if the learning rate had been doubled.

</details>

<details>
<summary>A regression always predicts the average of the targets, and there is no error. What do you look at first?</summary>

The shapes of prediction and target. `(n, 1)` and `(n,)` are broadcast to `(n, n)`, and every prediction is compared with every target.

</details>
