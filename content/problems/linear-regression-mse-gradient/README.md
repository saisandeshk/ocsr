---
name: linear-regression-mse-gradient
title: Which way should the line move?
tags: [machine-learning, linear-regression, gradients]
difficulty: Intermediate
---

## Statement

To fit a line to data, start with any line and move it a little, again and again, so that the error falls. The gradient tells the direction. For every weight, it says how fast the loss grows when that weight grows, and so the way down is the opposite one.

Take a [linear model](linear-regression-hypothesis-function), $\hat{Y} = X W^\top + b$, and the mean of all squared errors as its loss:

$$L = \frac{1}{N K} \sum_{n, k} (\hat{y}_{nk} - y_{nk})^2$$

Write `mse_gradient(input, weight, bias, target)`. It returns the pair `(grad_weight, grad_bias)`, the derivatives of $L$ by each weight and by each bias.

| | shape |
| --- | --- |
| `input` | $(N, D)$ |
| `weight` and `grad_weight` | $(K, D)$ |
| `bias` and `grad_bias` | $(K,)$, or both `None` |
| `target` | $(N, K)$ |

### Example

The line $2x + 1$ predicts 7 for 3, and the target is 5. It is 2 too high. Both numbers have to fall, and the weight more strongly, because it is multiplied by 3.

```python
X, W, b = np.array([[3.0]]), np.array([[2.0]]), np.array([1.0])
print(mse_gradient(X, W, b, np.array([[5.0]])))
```

```text output
(array([[12.]]), array([4.]))
```

### Rules

- The mean goes over all $N \cdot K$ numbers.
- Without a bias, `grad_bias` is `None`.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: first the predictions</summary>

By how much does the loss change if a single prediction $\hat{y}_{nk}$ grows? Write down this derivative. It is an array of the shape $(N, K)$, and everything else follows from it.

</details>

<details>
<summary>Hint 2: from a prediction to a weight</summary>

The weight $w_{kd}$ takes part in the predictions of all $N$ examples, and in each it is multiplied by $x_{nd}$. So its derivative is a sum over $n$ of two factors. Which matrix product is this sum?

</details>

<details>
<summary>Hint 3: the shape tells the order</summary>

You have arrays of the shapes $(N, K)$ and $(N, D)$, and the result must be $(K, D)$. There is only one way to multiply them. For the bias, the sum over $n$ remains.

</details>

## Theory

### The chain rule, step by step

For one prediction, $\frac{\partial L}{\partial \hat{y}_{nk}} = \frac{2}{NK} (\hat{y}_{nk} - y_{nk})$. Let us call this $e_{nk}$.

A weight acts on the loss through all the predictions that it takes part in. The chain rule adds up these ways:

$$\frac{\partial L}{\partial w_{kd}} = \sum_n e_{nk}\, x_{nd}, \qquad \frac{\partial L}{\partial b_k} = \sum_n e_{nk}$$

The first sum is the matrix product $E^\top X$. The bias is a weight whose feature is always 1, so its formula is the first one with $x_{nd} = 1$.

### What the formula says

A weight is changed strongly if the error and its feature go together over many examples. If the model is too high whenever $x_d$ is large, the sum is large and the weight falls. If the errors have nothing to do with $x_d$, the terms cancel out. At the best line, no feature can explain the rest of the errors: $E^\top X = 0$.

## Explanation

The factor $\frac{2}{NK}$ is put into the errors once, and both gradients have it. Forgetting the 2 or dividing by $N$ alone does not show at first, since the direction stays right. The steps only have another length, and a learning rate that worked elsewhere does not work any more.

You can check every gradient without any theory: change one weight by a tiny $\epsilon$ in both directions and look at the loss, $\frac{L(w + \epsilon) - L(w - \epsilon)}{2 \epsilon}$. The tests do this. It takes two runs for each weight, so it is good for checking and useless for training.

## Afterwards

<details>
<summary>What is the gradient of the mean squared error by the weights of a linear model?</summary>

$\frac{2}{NK} (\hat{Y} - Y)^\top X$: the errors times the features, added up over all examples.

</details>

<details>
<summary>What does it mean if the gradient of a weight is 0?</summary>

The errors have nothing to do with its feature any more: over all examples, the products of error and feature cancel out.

</details>

<details>
<summary>How can you check a gradient that you have worked out?</summary>

Change one weight by a tiny amount in both directions, and compare the slope of the loss between them with your number.

</details>
