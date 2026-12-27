---
name: txf-block-feedforward-sublayer
title: "The layer that works on each word alone, and its way back"
tags: [transformers, backpropagation]
difficulty: Intermediate
---

## Statement

A transformer block has two parts. In attention, the words exchange information. In the feed-forward layer, each word works on what it has collected, alone. It is a small network with one hidden layer, usually four times as wide as the word vectors, and it holds about two thirds of the parameters of a block.

**Forward.** `feedforward_sublayer(x, weight1, bias1, weight2, bias2)` computes

$$y = \operatorname{GELU}(x W_1^\top + b_1)\, W_2^\top + b_2$$

**Backward.** `feedforward_backward(grad_output, x, weight1, bias1, weight2, bias2)` takes the gradient for $y$ and returns five gradients, `(grad_x, grad_weight1, grad_bias1, grad_weight2, grad_bias2)`.

| array | shape |
|---|---|
| `x`, `y`, `grad_output` | `(..., d)` |
| `weight1`, `bias1` | `(h, d)`, `(h,)` |
| `weight2`, `bias2` | `(d, h)`, `(d,)` |

The parts are there for you, forward and backward: `linear_forward(x, weight, bias)` and `linear_backward(grad_output, x, weight)`, which returns `(grad_x, grad_weight, grad_bias)`, and `gelu_forward(x)` and `gelu_backward(grad_output, x)`.

### Example

Two positions and a hidden layer of three. The second position is 0, so only the biases speak there. Its gradient is not 0 all the same.

```python
x = np.array([[1.0, -1.0], [0.0, 0.0]])
W1, b1 = np.array([[1.0, 0], [0, 1], [1, 1]]), np.zeros(3)
W2, b2 = np.array([[1.0, 0, 1], [0, 1, 1]]), np.array([0.0, 5.0])
print(feedforward_sublayer(x, W1, b1, W2, b2).round(3))
grads = feedforward_backward(np.ones((2, 2)), x, W1, b1, W2, b2)
print(grads[0].round(3))
```

```text output
[[0.841 4.841]
 [0.    5.   ]]
[[2.083 0.917]
 [1.5   1.5  ]]
```

### Rules

- Every position is computed on its own. Changing one changes no other.
- The gradients have the shapes of what they belong to.
- No loop. Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: name what lies in between</summary>

The forward pass has two values on its way: before the GELU and after it. Write both down with a name. The backward pass needs them.

</details>

<details>
<summary>Hint 2: the same steps in reverse</summary>

Forward it goes through a linear layer, the GELU, and another linear layer. Backward it is the same list from its end. What does each step need besides the gradient that comes in?

</details>

<details>
<summary>Hint 3: which x is meant</summary>

Each backward function wants the `x` that went **into** its step. For the second linear layer, that is not the `x` of the whole.

</details>

## Explanation

The backward pass is the forward pass read from its end. Each step takes the gradient of its output and the input that it had, and returns the gradient of that input. The only thing to get wrong is which input belongs to which step: the second linear layer had `hidden`, the GELU had the value before it, and the first linear layer had `x`.

Here the forward values are computed again inside the backward function. A framework keeps them from the forward pass, which costs memory instead of time. Some programs do both: they keep little and compute again what they need, which is called gradient checkpointing.

Without the GELU, the two linear layers would be one: $x W_1^\top W_2^\top$ is a single matrix product, however wide the hidden layer is.

The two thirds are counted like this. With a hidden layer of $4d$, the two weights here have $8d^2$ numbers. Attention has four matrices of $d^2$ for queries, keys, values and output. That is 8 to 4.

## Afterwards

<details>
<summary>What does the feed-forward layer of a transformer do that attention does not, and the other way round?</summary>

It works on each position alone and is not linear. Attention moves information between positions.

</details>

<details>
<summary>What happens if you leave out the activation between the two linear layers?</summary>

They collapse into one linear layer, and the wide hidden layer adds nothing.

</details>

<details>
<summary>Which values must a backward pass remember from the forward pass?</summary>

The input of every step: `x` for the first linear layer, the value before the activation, and the value after it for the second linear layer.

</details>
