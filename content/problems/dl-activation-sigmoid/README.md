---
name: dl-activation-sigmoid
title: Sigmoid, and its slope from the output alone
tags: [deep-learning, activations]
difficulty: Beginner
---

## Statement

The sigmoid turns any number into one between 0 and 1. It ends a classifier for yes or no, and it is the gate in an LSTM. Its slope has a rare property: whoever kept the output does not need the input again.

**Forward.** `sigmoid_forward(x)` returns, element by element,

$$y = \sigma(x) = \frac{1}{1 + e^{-x}}$$

**Backward.** `sigmoid_backward(grad_output, output)` gets the gradient $\partial L / \partial y$ and the output $y$ of the forward pass, but not $x$. It returns

$$\frac{\partial L}{\partial x} = \frac{\partial L}{\partial y} \cdot \sigma'(x)$$

Work out how $\sigma'(x)$ is written with $y$ alone. Everything has the shape of `x`.

### Example

The slope is largest in the middle, and even there it is only a quarter.

```python
y = sigmoid_forward(np.array([-2.0, 0.0, 2.0]))
print(y)
print(sigmoid_backward(np.ones(3), y))
```

```text output
[0.11920292 0.5        0.88079708]
[0.10499359 0.25       0.10499359]
```

### Rules

- `x` may have any shape and any size. No `inf` appears on the way, neither in `float64` for `x = -1000` nor in `float32`, where $e^{89}$ is already too large.
- Small results keep their digits: $\sigma(-50)$ is about $1.9 \cdot 10^{-22}$, and not 0.
- `float32` stays `float32`.

### Hints

<details>
<summary>Hint 1: the derivative</summary>

Take the derivative of $(1 + e^{-x})^{-1}$ on paper. You get a fraction with $(1 + e^{-x})^2$ below. Split it into two fractions: one of them is $y$. What is the other, compared to $y$?

</details>

<details>
<summary>Hint 2: where it overflows</summary>

For $x = -1000$ the formula asks for $e^{1000}$. Multiply it above and below by $e^{x}$. For which inputs is the new form safe, and for which the old one?

</details>

<details>
<summary>Hint 3: both forms in one</summary>

Both forms contain $e^{-|x|}$, which is never larger than 1. Compute that once. Then the two differ only in what stands above the line, and `np.where` can choose it.

</details>

## Theory

### The slope, written with the output

The derivative of $y = (1 + e^{-x})^{-1}$ is

$$y' = \frac{e^{-x}}{(1 + e^{-x})^2} = \frac{1}{1 + e^{-x}} \cdot \frac{e^{-x}}{1 + e^{-x}} = y\,(1 - y)$$

The second factor is $1 - y$, since the two fractions add up to 1.

### Why deep networks gave it up

$y(1 - y)$ is largest for $y = 1/2$, where it is $1/4$. So every sigmoid on the way back divides the gradient by at least 4. Ten of them leave at most $4^{-10}$ of it, about one millionth, unless the weights in between make up for it, and the first layers learn next to nothing. This is the vanishing gradient. It is why hidden layers use ReLU and its relatives, and the sigmoid is left for outputs and gates.

## Explanation

For $x \ge 0$ the code computes $1 / (1 + e^{-x})$, and for $x < 0$ the same fraction multiplied by $e^{x}$, which is $e^{x} / (1 + e^{x})$. In both, the only exponential is $e^{-|x|}$, so nothing can overflow, in any type.

Many programs clip `x` to the range from -500 to 500 instead. That silences the warning for `float64`, but not for `float32`, and it returns the same number for -500 and -600.

PyTorch's backward pass takes the output as well. For a classifier it offers `binary_cross_entropy_with_logits`, which joins the sigmoid with the logarithm of the loss, because $\log \sigma(x)$ taken in two steps is $-\infty$ as soon as the sigmoid has become 0.

## Afterwards

<details>
<summary>How do you write the slope of the sigmoid with its output $y$, and how large can it be?</summary>

$y(1 - y)$. At most $1/4$, for $y = 1/2$, which is at $x = 0$.

</details>

<details>
<summary>Why do gradients vanish in a deep network of sigmoids?</summary>

Each sigmoid multiplies the gradient by its slope, which is at most a quarter. Over many layers the product goes to 0.

</details>

<details>
<summary>How do you compute $\sigma(-1000)$ without an overflow?</summary>

As $e^{x} / (1 + e^{x})$, the same fraction multiplied by $e^{x}$ above and below. For negative `x` its exponential is smaller than 1.

</details>
