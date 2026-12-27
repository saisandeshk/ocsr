---
name: classification-bce-gradient
title: The gradient where everything cancels
tags: [machine-learning, logistic-regression, gradients]
difficulty: Intermediate
---

## Statement

A logistic model chains three things: a [weighted sum](linear-regression-hypothesis-function) $z = X w^\top + b$, the [sigmoid](classification-sigmoid) $p = \sigma(z)$, and the [cross-entropy](classification-bce-loss) as its loss. To train it, you need the derivatives of the loss by the weights and by the bias. Each of the three has a derivative that looks awkward by itself. Multiplied, almost everything cancels.

Write `bce_gradient(input, p, target)`. It returns the pair `(grad_weight, grad_bias)` for the mean loss over all $N$ examples.

| | shape | |
| --- | --- | --- |
| `input` | $(N, D)$ | |
| `p` | $(N, 1)$ | the probabilities that the model has predicted |
| `target` | $(N, 1)$ | 0 or 1 |
| `grad_weight` | $(1, D)$ | |
| `grad_bias` | $(1,)$ | |

You do not get the weights. They are not needed.

### Example

Both examples have a predicted probability of one half. The first should be a 1, the second a 0. The weight has to grow, so that the first score rises more than the second.

```python
X = np.array([[4.0], [1.0]])
print(bce_gradient(X, np.array([[0.5], [0.5]]), np.array([[1.0], [0.0]])))
```

```text output
(array([[-0.75]]), array([0.]))
```

### Rules

- The function works for probabilities of exactly 0 and 1 as well, without a division by zero.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: three derivatives</summary>

For one example you need $\frac{\partial L}{\partial p}$, $\frac{\partial p}{\partial z}$ and $\frac{\partial z}{\partial w_d}$. The second one is $p(1-p)$. Write down the first with a common denominator.

</details>

<details>
<summary>Hint 2: what is left</summary>

Multiply the first two. If a fraction is left, look again: $p(1 - p)$ stands above and below the line.

</details>

<details>
<summary>Hint 3: over all examples</summary>

From here on it is the [gradient of the linear model](linear-regression-mse-gradient), with another error and another factor in front. Which one?

</details>

## Theory

### The calculation

For one example the loss is $L = -y \ln p - (1 - y) \ln(1 - p)$. Its derivative by the probability is

$$\frac{\partial L}{\partial p} = -\frac{y}{p} + \frac{1 - y}{1 - p} = \frac{p - y}{p(1 - p)}$$

The derivative of the sigmoid is $\frac{\partial p}{\partial z} = p(1 - p)$. The product is

$$\frac{\partial L}{\partial z} = p - y$$

The prediction minus the truth, and nothing else. With $\frac{\partial z}{\partial w_d} = x_d$ and the mean over $N$ examples:

$$\frac{\partial L}{\partial w} = \frac{1}{N} (p - y)^\top X, \qquad \frac{\partial L}{\partial b} = \frac{1}{N} \sum_n (p_n - y_n)$$

### Why this is no accident, and why it matters

With the squared error in place of the cross-entropy, the factor $p(1-p)$ would stay. For a model that is sure and wrong, it is almost 0, so there would be hardly any gradient exactly where the mistake is largest. The logarithm in the loss is the exact counterpart of the exponential in the sigmoid. That is why the two are used together. Softmax and its cross-entropy fit in the same way, and the result there is $p - y$ again.

## Explanation

The code uses the result of the calculation, not its steps. If one computed $\frac{y}{p}$ first and multiplied later, a probability of 0 would give $0 / 0$. The formula that has been worked out on paper is shorter, faster, and has no such places.

There is no factor 2, as in the squared error, and the mean is over the $N$ examples.

At the best weights, the gradient by the bias is 0. This means that the mean of the predicted probabilities equals the share of ones in the training data. A logistic model has this right without anyone having asked for it.

## Afterwards

<details>
<summary>What is the derivative of the cross-entropy by the score, for one example?</summary>

$p - y$, the predicted probability minus the truth. The derivative of the sigmoid has canceled out.

</details>

<details>
<summary>Why is a classifier not trained with the squared error of its probabilities?</summary>

The gradient would keep the factor $p(1 - p)$, which is almost 0 when the model is sure. It would hardly learn from its worst mistakes.

</details>
