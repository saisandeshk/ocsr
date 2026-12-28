---
name: numpy-incompatible-shapes-and-errors
title: The shapes fit, and the answer is wrong
tags: [numpy, broadcasting, debugging]
difficulty: Intermediate
---

## Statement

A model gives its predictions with the shape $(N, 1)$, the right answers have the shape $(N,)$. `((prediction - target) ** 2).mean()` runs without an error. Broadcasting has made a table of $N \times N$ differences, every prediction against every answer. A perfect model gets a bad score. Worse, whoever trains with this error gets a model that says the same for every input.

An error message about shapes is a stroke of luck. The dangerous shapes are those that fit by accident. Write two functions.

- `common_shape(a, b)` tells what two shapes become when they meet, as a tuple, or `None` if NumPy would raise an error. Line them up at the right end. Two lengths go together if they are equal or if one of them is 1, and then the other one is the result. Where one shape has no axis any more, the axis of the other one stays.
- `mean_squared_error(prediction, target)` returns the mean of the squared differences of $N$ pairs, as a `float`. Each of the two may have the shape $(N,)$ or $(N, 1)$. Everything else raises a `ValueError`: any other number of axes, or two different $N$, also if one of them is 1.

### Example

The predictions are perfect, and only the shape is another one.

```python
target = np.array([1.0, 2.0, 3.0, 6.0])
prediction = target[:, None]
print(common_shape(prediction.shape, target.shape))
print(((prediction - target) ** 2).mean(), mean_squared_error(prediction, target))
print(common_shape((8, 1, 6, 1), (7, 1, 5)), common_shape((2, 3), (2,)))
```

```text output
(4, 4)
7.0 0.0
(8, 7, 6, 5) None
```

### Rules

- `common_shape` works out the rule itself, without `np.broadcast_shapes`, `np.broadcast` or any array. A shape can be empty, `()`, as for a single number. A length can be 0, and 0 goes together with 0 and with 1.
- $N$ is at least 1. A table $(N, 2)$ or a shape such as $(1, N)$ with $N > 1$ is an error in `mean_squared_error`.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: from the right</summary>

Fill the shorter shape up with ones on the left. Then both have the same number of axes, and you can compare them in pairs. Is the result the larger one of the two lengths? Look at 0 and 1.

</details>

<details>
<summary>Hint 2: ask before you subtract</summary>

Bring both into the shape $(N,)$ first, and check on the way that this is allowed. For two arrays with one axis, there is only one more thing that can go wrong.

</details>

## Theory

### What the wrong error rewards

Let $p_i$ be the predictions and $y_j$ the answers. The table of all pairs has the mean

$$\frac{1}{N^2} \sum_i \sum_j (p_i - y_j)^2 = \frac{1}{N} \sum_i (p_i - \bar y)^2 + \operatorname{var}(y)$$

because for a fixed $p_i$, the mean over all $y_j$ is the squared distance to their mean $\bar y$, plus their variance. The answer that belongs to $p_i$ does not occur in it any more. The sum is smallest if every $p_i$ is $\bar y$. So the training runs, the error falls and stops at the variance, and the model has learned to say the mean.

If a model for numbers gives the same output for all inputs, look at this place first.

For perfect predictions, $p = y$, both parts are the variance. That is the 7.0 in the example: twice the variance of the four answers, 3.5.

## Explanation

Broadcasting is worth its risk, but only where you want it. At the border of a function you know which shapes make sense, so say it there. One line `assert prediction.shape == target.shape` before a loss saves days.

PyTorch gives a warning in `mse_loss` if the two shapes differ, and calculates anyway. scikit-learn's functions refuse tables that do not match.

A similar accident: `x - x.mean(axis=1)` for a table $(N, D)$ subtracts means with the shape $(N,)$. If $N \ne D$, there is an error. If the table happens to be square, each *column* gets the mean of a row. With `keepdims=True` the means have the shape $(N, 1)$, and it is right for all sizes. This is why a test should never use a square table.

The result is not always the larger length: 0 and 1 give 0. An empty array and a single number make an empty array.

## Afterwards

<details>
<summary>What is the shape of <code>a - b</code> if <code>a</code> is <code>(N, 1)</code> and <code>b</code> is <code>(N,)</code>?</summary>

$(N, N)$. Lined up at the right end, 1 meets $N$, and the missing axis of `b` meets $N$.

</details>

<details>
<summary>A model for numbers predicts the mean for every input. Which mistake with shapes can cause this?</summary>

The loss was computed for $(N, 1)$ against $(N,)$. Then every prediction is compared with all answers, and the mean of the answers is the best choice for each.

</details>

<details>
<summary>Why should the table in a test not be square?</summary>

With equal lengths, a mixed-up axis still fits, and the wrong result has the right shape.

</details>
