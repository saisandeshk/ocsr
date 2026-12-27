---
name: linear-regression-mse-loss
title: The mean squared error, and how it lies
tags: [machine-learning, linear-regression, loss, broadcasting]
difficulty: Beginner
---

## Statement

How far off are the predictions? The *mean squared error* takes the difference to the target for each number, squares it, and takes the mean:

$$\text{MSE} = \frac{1}{N} \sum_{n=1}^{N} (\hat{y}_n - y_n)^2$$

Write `mse_loss(input, target, reduction="mean")`. `input` holds the predictions, and both arrays have the same shape, whatever it is. The third argument says what to return:

- `"mean"`: the mean over all numbers, as a `float`
- `"sum"`: their sum, as a `float`
- `"none"`: all squared errors, as an array of the same shape

There is one mistake with this loss that nearly everybody makes once. A model often returns the shape $(N, 1)$, while the targets are $(N,)$. NumPy finds a way to subtract them all the same, and the result is a table of the shape $(N, N)$: every prediction minus every target. The number that comes out looks like a loss and means nothing. Your function has to refuse.

### Example

All three predictions are right. The first line shows what comes out when nobody looks at the shapes.

```python
predictions, targets = np.array([[1.0], [2.0], [3.0]]), np.array([1.0, 2.0, 3.0])
print(np.mean((predictions - targets) ** 2))
print(mse_loss(predictions[:, 0], targets))
print(mse_loss(np.array([1.0, 5.0]), np.array([2.0, 2.0]), reduction="none"))
```

```text output
1.3333333333333333
0.0
[1. 9.]
```

### Rules

- If the shapes differ, raise a `ValueError`, even if NumPy could subtract the arrays.
- Any other word for `reduction` raises a `ValueError` as well.
- Neither array is changed.

### Hints

<details>
<summary>Hint 1: before anything else</summary>

`input.shape` and `target.shape` are tuples, and tuples can be compared with `!=`. Say in the text of the error which two shapes came in. Whoever reads it will be glad.

</details>

<details>
<summary>Hint 2: three endings</summary>

All three begin with the same array of squared errors. Compute it once.

</details>

## Theory

### Why squared

With the plain difference, an error of $+5$ and one of $-5$ would cancel out. The square removes the sign, and it does two things more. It punishes large errors much harder than small ones: an error of 10 counts as much as a hundred errors of 1. And it is smooth everywhere, so its derivative says at every point which way to go. The absolute error has neither property.

The best constant prediction for the squared error is the mean of the targets. For the absolute error it is the median, which does not move when one target is far away from all others.

### How the table comes about

NumPy lines shapes up from the right. $(3, 1)$ and $(3,)$ become $(3, 1)$ and $(1, 3)$, and each axis of length 1 is stretched. The result is $(3, 3)$. The rule is the same one that lets you subtract the mean of each column, and usually it is what you want.

## Explanation

The mean over all numbers of an array of the shape $(N, K)$ divides by $N \cdot K$, not by $N$. PyTorch does the same with `reduction="mean"`. For a model with several outputs the loss is therefore smaller than in a book that divides by $N$ only, and so are the gradients.

`torch.nn.functional.mse_loss` does not refuse different shapes. It warns, computes the table, and goes on. A model that is trained on it learns to predict the mean of all targets, for every input. When a model does exactly this, the shapes are the first thing to look at.

`float(...)` around the mean gives an ordinary Python number, which can be written into a JSON file. A `np.float64` looks the same when it is printed.

## Afterwards

<details>
<summary>The predictions have the shape (N, 1) and the targets (N,). What is their difference?</summary>

A table of the shape (N, N) with every prediction minus every target. NumPy stretches both, and there is no error.

</details>

<details>
<summary>A model predicts the same number for every input, about the mean of the targets. Where do you look first?</summary>

At the shapes in the loss. If each prediction is compared with every target, the mean is the best that it can do.

</details>

<details>
<summary>How many errors of 1 count as much as one error of 10 in the squared error?</summary>

A hundred. This is why a few outliers can decide the result.

</details>
