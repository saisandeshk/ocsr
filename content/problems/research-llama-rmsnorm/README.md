---
name: research-llama-rmsnorm
title: What a norm does on the way back
tags: [normalization, gradients, transformers]
difficulty: Advanced
---

## Statement

[RMSNorm](txf-block-rmsnorm) brings a vector to size 1 before a layer gets it. On the way back, it does something equally useful, and hardly anybody has looked at it: whatever gradient comes in, the one that goes out never makes the vector longer or shorter, and it is small where the vector is large.

For the last axis of `x`, with $d$ numbers and a learned factor $\gamma$ for each,

$$r = \sqrt{\frac1d \sum_i x_i^2 + \varepsilon} \qquad\qquad y = \gamma \cdot \frac{x}{r}$$

- `forward(x, gamma, eps=1e-6)` returns $y$. `x` is $(\dots, d)$ and `gamma` is $(d,)$.
- `backward(grad_y, x, gamma, eps=1e-6)` returns two gradients: for `x`, with its shape, and for `gamma`, $(d,)$. `grad_y` has the shape of $y$ and holds the derivative of the loss with respect to each of its numbers.

### Example

The same vector, and one a hundred times as long. Both give the same output. The gradient that goes back is perpendicular to the vector, and for the long one it is a hundred times smaller.

```python
x, gamma = np.array([1.0, 2.0, -2.0, 4.0]), np.ones(4)
grad_y = np.array([1.0, 0.0, 0.0, 0.0])
for v in (x, 100 * x):
    grad_x, _ = backward(grad_y, v, gamma)
    print(forward(v, gamma).round(3), grad_x.round(4), f"{abs(grad_x @ v):.6f}")
```

```text output
[ 0.4  0.8 -0.8  1.6] [ 0.384 -0.032  0.032 -0.064] 0.000000
[ 0.4  0.8 -0.8  1.6] [ 0.0038 -0.0003  0.0003 -0.0006] 0.000000
```

### Rules

- `x` can have any number of axes in front, such as batch and text. The gradient for `gamma` is the sum over all of them.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: every output depends on every input</summary>

$y_i$ contains $x_i$ directly, and through $r$ all other $x_j$. So the derivative has two parts. What is $\frac{\partial r}{\partial x_j}$?

</details>

<details>
<summary>Hint 2: without a matrix of derivatives</summary>

Collect the second part for all $i$ first: it is a single number for each vector, $\sum_i g_i\, \gamma_i\, x_i$. Then each $x_j$ gets its share of it.

</details>

<details>
<summary>Hint 3: which axes to sum over</summary>

One `gamma` serves all vectors. `reshape(-1, d)` makes one long list of them, and then the sum runs over the first axis.

</details>

## Theory

### The gradient

With $\frac{\partial r}{\partial x_j} = \frac{x_j}{d\, r}$, and $g$ for the incoming gradient times $\gamma$:

$$\frac{\partial L}{\partial x_j} = \frac{1}{r} \left( g_j - x_j \cdot \frac{\sum_i g_i x_i}{d\, r^2} \right)$$

The bracket is $g$ without its part in the direction of $x$. Without $\varepsilon$, it would be exactly perpendicular to $x$.

### Why that must be so

The output does not change if $x$ gets longer. So no small step along $x$ can change the loss, and the gradient cannot have a part in this direction. The factor $\frac1r$ in front follows from the same thought: a vector that is a hundred times as long has to move a hundred times as far to turn by the same angle, so the same number moves the loss a hundredth as much.

### What it does for the training

A layer cannot push its input to larger and larger numbers, because there is nothing to be gained by it. The gradients that come out of a block have about the same size, wherever the block stands and however large the vector has become. In a [residual network](research-residual-gradient), where the vector grows from block to block, that is what keeps the training calm.

## Explanation

The two parts can be computed without ever writing down the $d \times d$ matrix of all derivatives. For $d = 4096$, that matrix would have 16 million numbers for each token.

The same property holds for the weights before a norm. If a matrix gets twice as large, the output after the norm stays the same, and its gradient is halved. So its effective learning rate falls as its weights grow, and [weight decay](dl-training-adamw-decoupled-weight-decay) is what keeps it from falling asleep.

An error that is often made is to take $r$ for a constant. Then the second part is missing, and the training still works somehow. Only a comparison with [small steps](dl-core-numerical-gradient-checking) shows it.

## Afterwards

<details>
<summary>Why is the gradient that goes back through a norm perpendicular to its input?</summary>

Making the input longer does not change the output. So the loss does not change in this direction, and the gradient has no part in it.

</details>

<details>
<summary>What happens to the gradient if the input of a norm becomes ten times as large?</summary>

It becomes ten times as small. The output is the same, but the input has to move ten times as far for the same effect.

</details>
