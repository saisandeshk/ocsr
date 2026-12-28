---
name: problem-145-detect-vanishing-gradients
title: In which layer does the signal die?
tags: [training, gradients]
difficulty: Intermediate
---

## Statement

The loss of a deep network does not move. One look at the gradient of the whole network says "small", and that does not help. The gradient *of each layer* shows more: near the output it is healthy, and with every layer toward the input it gets five times smaller. The first layers learn nothing.

For a chain of layers without bias, $h_l = a(h_{l-1} W_l)$, begin with the input $h_0 = X$. Write `layer_gradients(weights, X, grad_out, act, slope)`. `weights` is a list of $L$ arrays, $W_l$ with the shape $(D_{l-1}, D_l)$, and `X` has the shape $(N, D_0)$. `act` is the activation and `slope` its derivative, both for arrays. `grad_out` is the gradient of the loss with respect to the last output $h_L$, with the shape $(N, D_L)$. Return a list with the norm of the gradient of each $W_l$, from the first layer to the last, as floats.

The way back: let $G_L$ be `grad_out`, and $z_l = h_{l-1} W_l$. Then for each layer, from the last to the first,

$$\Delta_l = G_l \odot a'(z_l), \qquad \frac{\partial \mathcal L}{\partial W_l} = h_{l-1}^\top \Delta_l, \qquad G_{l-1} = \Delta_l W_l^\top$$

### Example

Eight layers with 64 units, once with the sigmoid and once with ReLU, both with weights of a good size.

```python
rng = np.random.default_rng(0)
X, g = rng.normal(size=(32, 64)), rng.normal(size=(32, 64))
sigmoid = lambda z: 1 / (1 + np.exp(-z))
for act, slope, size in (
    (sigmoid, lambda z: sigmoid(z) * (1 - sigmoid(z)), 1 / 8),
    (lambda z: np.maximum(z, 0), lambda z: (z > 0) * 1.0, np.sqrt(2) / 8),
):
    weights = [rng.normal(0, size, (64, 64)) for _ in range(8)]
    norms = layer_gradients(weights, X, g, act, slope)
    print(" ".join(f"{v:.0e}" for v in norms))
```

```text output
3e-03 9e-03 4e-02 2e-01 7e-01 3e+00 1e+01 5e+01
3e+02 2e+02 2e+02 2e+02 2e+02 2e+02 2e+02 2e+02
```

### Rules

- The norm is the Euclidean one over all entries of the array.
- The layers may have different widths.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: what has to be kept on the way forward?</summary>

For the way back, each layer needs its input $h_{l-1}$ and its $z_l$. Two lists are enough.

</details>

<details>
<summary>Hint 2: the order of the result</summary>

The norms are found from the last layer to the first, and are wanted the other way round.

</details>

## Theory

### A product of many small numbers

Going back through one layer, the gradient is multiplied by the slope of the activation and by the weights. The slope of the sigmoid is at most $\frac14$, at 0, and smaller everywhere else. With weights that keep the length of a vector, each layer divides the gradient by four or more. After 8 layers, that is a factor of about $4^{-7} \approx 6 \cdot 10^{-5}$ between the last and the first, close to what the example shows.

The slope of ReLU is 1 or 0. About half of the units pass the gradient on in full, and the $\sqrt2$ in the size of the weights makes up for the other half. So the norms stay.

### Three ways out

- *Another activation*, one with a slope near 1 where the numbers are.
- *The right size of the weights.* Too small, and the product shrinks. Too large, and it explodes.
- *A way around the layers.* With a [residual connection](vision-modern-residual-block), $h_l = h_{l-1} + a(\cdot)$, the gradient has a path on which nothing is multiplied.

## Explanation

This is the backward pass of a small network, with a list of norms as its result. The formula for the way back comes from the [gradient of a matrix product](dl-core-backward-matmul).

In PyTorch, one gets the same numbers after `loss.backward()` with `[p.grad.norm() for p in model.parameters()]`. Plot them by layer, on a logarithmic axis: a straight line that falls toward the input is this disease.

More telling than the norm of the gradient is its ratio to the weights: with a plain step, $\text{lr} \cdot \lVert g \rVert / \lVert W \rVert$ says by which share the layer changes. About a thousandth is healthy.

## Afterwards

<details>
<summary>Why do gradients vanish in a deep network with sigmoids?</summary>

Each layer multiplies the gradient by the slope of the sigmoid, which is at most 1/4. Over many layers, the product goes to 0.

</details>

<details>
<summary>The loss does not move. What do you look at first?</summary>

The norm of the gradient in each layer. If it falls steadily toward the input, the signal dies on the way. If all of them are 0, something is cut off entirely.

</details>
