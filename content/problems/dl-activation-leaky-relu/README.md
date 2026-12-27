---
name: dl-activation-leaky-relu
title: "Leaky ReLU: a unit that can come back"
tags: [deep-learning, activations]
difficulty: Beginner
---

## Statement

A ReLU whose input is negative for all the data has the slope 0, gets no gradient, and stays that way for good. Leaky ReLU keeps a small slope on the left, so that such a unit still hears in which direction it should move.

**Forward.** `leaky_relu_forward(x, negative_slope=0.01)` returns, element by element,

$$y = \begin{cases} x & x > 0 \\ s \cdot x & x \le 0 \end{cases}$$

where $s$ is `negative_slope`.

**Backward.** `leaky_relu_backward(grad_output, x, negative_slope=0.01)` gets $\partial L / \partial y$ and the input $x$, and returns $\partial L / \partial x$. Everything has the shape of `x`.

### Example

The same gradient comes in everywhere. On the left a fifth of it passes, where a ReLU would let nothing through.

```python
x = np.array([-2.0, -0.5, 3.0])
print(leaky_relu_forward(x, negative_slope=0.2))
print(leaky_relu_backward(np.array([1.0, 1.0, 1.0]), x, negative_slope=0.2))
```

```text output
[-0.4 -0.1  3. ]
[0.2 0.2 1. ]
```

### Rules

- At exactly 0 the slope is the one on the left, $s$, as in PyTorch.
- `negative_slope=0` gives an ordinary ReLU.
- `float32` stays `float32`, in both directions.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: two slopes</summary>

Draw the function. How many slopes does it have, and what decides which of them counts for an element?

</details>

<details>
<summary>Hint 2: choosing for each element</summary>

`np.where(condition, a, b)` takes `a` where the condition holds, and `b` elsewhere. What are `a` and `b` in the forward pass?

</details>

<details>
<summary>Hint 3: keeping the type</summary>

`np.where(x > 0, 1.0, 0.01)` knows nothing about the type of `x`, and gives `float64`. What could you choose between, so that both choices have the type of `grad_output` already?

</details>

## Theory

### How a unit dies, and how it comes back

Take one unit $y = f(w)$ with $w = -1$, the target 1, and the loss $\frac{1}{2}(y - 1)^2$. The gradient for $w$ is $(y - 1) \cdot f'(w)$.

With ReLU, $y = 0$ and $f'(w) = 0$. The error is as large as can be, and the gradient is 0. The next step is the same, and so is every other.

With a slope of 0.01 on the left, $y = -0.01$ and the gradient is $-1.01 \cdot 0.01 \approx -0.01$. It is small, but it has the right sign: each step raises $w$ a little, until it gets above 0. From there the full gradient takes over.

## Explanation

Both functions have the same form. The backward pass chooses for each element between the gradient itself and the gradient times the slope, and the choice depends on `x`, not on the gradient.

Building an array of slopes first, as in `grad_output * np.where(x > 0, 1.0, negative_slope)`, gives the right numbers in the wrong type. That array is `float64`, and the gradient of a `float32` network becomes `float64` from here on.

PyTorch has `torch.nn.LeakyReLU(0.01)`. The slope is a fixed number that you choose. In [PReLU](dl-activation-prelu) it is learned.

## Afterwards

<details>
<summary>What does Leaky ReLU change about a unit whose input is always negative?</summary>

It still gets a gradient, a small one with the right sign. So its weights can move until the input becomes positive again. With ReLU the gradient is 0, and nothing changes.

</details>

<details>
<summary>`grad` is `float32`. Which type has `grad * np.where(x > 0, 1.0, 0.01)`?</summary>

`float64`. `np.where` builds a `float64` array from the two Python numbers, and the wider type wins.

</details>
