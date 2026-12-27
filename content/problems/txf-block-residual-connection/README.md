---
name: txf-block-residual-connection
title: "A way past every layer"
tags: [transformers, backpropagation]
difficulty: Intermediate
---

## Statement

If you stack layer on layer, a deep network learns worse than a shallow one, although it could do more. The gradient has to pass through every layer on its way back, and each one can make it smaller. A residual connection gives it a way past: the layer does not replace its input, it adds something to it.

$$y = x + f(x)$$

**One connection.** `residual_connection(x, sublayer_output)` returns $y$, where `sublayer_output` is $f(x)$. `residual_connection_backward(grad_output)` returns the gradients for its two inputs, `(grad_x, grad_sublayer_output)`.

**Many of them.** `gradient_at_input(grad_output, weights, residual=True)` shows what that does to a deep network. It has a layer for each matrix of the list `weights`, in this order, and each computes `x @ W.T`, with `W` of shape `(d, d)`. With `residual=True`, each layer adds its result to its input. The function takes the gradient at the end, `(..., d)`, and returns the gradient at the input of the first layer.

### Example

Twenty layers with a single small weight, 0.1. Without the way past, only the twentieth power of 0.1 is left of the gradient.

```python
weights = [np.array([[0.1]])] * 20
for residual in (False, True):
    grad = gradient_at_input(np.array([1.0]), weights, residual)
    print(residual, f"{grad[0]:.3g}")
```

```text output
False 1e-20
True 6.73
```

### Rules

- All arrays keep their shapes. `x` stays as it was: no `x += …`.
- With an empty list of weights, the gradient comes back unchanged.
- `W` need not be symmetric, and the layers differ, so the order matters.

### Hints

<details>
<summary>Hint 1: the gradient of a sum</summary>

If you raise $x$ by a little and leave $f(x)$ alone, by how much does $y$ rise? And the other way round?

</details>

<details>
<summary>Hint 2: which layer comes first on the way back</summary>

The output of the last layer is where you start. Through which layer does the gradient go first?

</details>

<details>
<summary>Hint 3: two ways that meet</summary>

With a residual connection, $x$ is used twice: as it is, and by the layer. What do you do with the two gradients that arrive at it? For the layer alone, see [the backward pass of a linear layer](dl-training-linear-backward).

</details>

## Theory

### What is left after many layers

A layer alone multiplies the gradient by $W$. After $L$ layers it has been multiplied $L$ times, and if each step leaves a tenth of it, $0.1^L$ is left in the end. With the connection, each step multiplies it by $I + W$. For two layers,

$$(I + W_1)(I + W_2) = I + W_1 + W_2 + W_1 W_2$$

Each term is one way through the network. The gradient can go through both layers, through one of them, or past both. The way past all layers, $I$, is there for any depth, so the first layer always hears something from the loss.

## Explanation

Adding spreads the gradient to both inputs unchanged, so the backward pass of one connection has nothing to compute. In the deep network the two ways meet again at each $x$, and there the gradients are added: `grad + grad @ W`. This is the usual rule for a value that is used twice.

`residual_connection` returns a new array. With `x += sublayer_output` the caller's array would change too, and so would the values that the layer kept for its backward pass.

A layer that does nothing yet is good in this design. If its weights are 0, the whole network passes its input through, and learning begins from there. That is why networks with hundreds of layers can be trained at all, and why the last layer of a branch often starts [at small weights](txf-block-stack-blocks).

Both terms must have the same shape. It is the reason why all layers of a transformer give out vectors of the length they get.

## Afterwards

<details>
<summary>What does a residual connection do to the gradient on the way back?</summary>

It passes it on unchanged past the layer, and adds what comes through the layer. Even after many layers there is a direct way to the first one.

</details>

<details>
<summary>What does a block with a residual connection compute when all its weights are 0?</summary>

Its input, unchanged. A plain layer would give 0, and nothing would get through.

</details>
