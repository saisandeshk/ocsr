---
name: dl-activation-relu
title: ReLU, and which gradients it lets through
tags: [deep-learning, activations]
difficulty: Beginner
---

## Statement

Between two linear layers there has to be something that is not linear, or the two would be one layer. ReLU is the most common choice: it keeps what is positive and turns the rest into 0. On the way back it decides which gradients reach the layer before it.

Write the two directions, element by element.

**Forward.** `relu_forward(x)` returns

$$y = \max(0, x)$$

**Backward.** `relu_backward(grad_output, x)` gets $\partial L / \partial y$, the gradient of the loss for the output, and the `x` of the forward pass. It returns $\partial L / \partial x$: the gradient passes where `x` was positive, and is 0 elsewhere. Everything has the shape of `x`.

### Example

The second gradient belongs to an input of 0, the third to a positive one. Only the third gets through, with its sign.

```python
x = np.array([-2.0, 0.0, 3.0])
grad_output = np.array([0.5, 0.5, -1.0])
print(relu_forward(x))
print(relu_backward(grad_output, x))
```

```text output
[0. 0. 3.]
[ 0.  0. -1.]
```

### Rules

- `x` may have any shape.
- At exactly 0 there is no slope. Take 0, as PyTorch does.
- Whether a gradient passes depends on `x`, never on the gradient itself.
- `float32` stays `float32`, and nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: draw it</summary>

Sketch $\max(0, x)$. What is its slope on the left of 0, and what on the right?

</details>

<details>
<summary>Hint 2: the chain rule for one element</summary>

`y[i]` depends on `x[i]` alone. So the gradient for `x[i]` is the gradient for `y[i]` times the slope at `x[i]`.

</details>

<details>
<summary>Hint 3: a slope that is 0 or 1</summary>

The comparison `x > 0` gives an array of booleans. What do you get when you multiply an array of floats by it?

</details>

## Explanation

The slope is 0 or 1, so the backward pass is a mask. A boolean array takes the type of what it is multiplied with, and `float32` stays what it was.

Two mistakes are common. Applying ReLU to the gradient, `np.maximum(0, grad_output)`, throws away every negative gradient, and with them half of the directions a weight can move in. Comparing with `>=` lets gradients through for inputs of exactly 0.

A unit whose input is negative for all the data gets no gradient at all, so its weights never change again. This is called a dead ReLU, and it is why variants with a small slope on the left exist, such as [Leaky ReLU](dl-activation-leaky-relu).

PyTorch keeps the output for the backward pass and not the input. `y > 0` and `x > 0` say the same.

## Afterwards

<details>
<summary>An input of a ReLU is -2, and the gradient for its output is 5. What is the gradient for the input?</summary>

It is 0. The unit was closed in the forward pass, so nothing passes on the way back, however large it is.

</details>

<details>
<summary>What is a dead ReLU, and why does it not recover?</summary>

A unit whose input is negative for every example. Its output is 0 and its slope is 0, so its weights get no gradient and stay as they are.

</details>

<details>
<summary>Why does a network need an activation between two linear layers?</summary>

Without one, $W_2 (W_1 x)$ is $(W_2 W_1) x$: a single linear layer with another matrix.

</details>
