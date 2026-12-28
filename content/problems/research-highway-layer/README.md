---
name: research-highway-layer
title: A gate that lets the input pass (highway networks)
tags: [deep-learning, gates, depth]
difficulty: Intermediate
---

## Statement

A plain layer replaces its input by something new. After fifty of them, little is left of what came in, and little of the gradient finds its way back. A *highway* layer asks for each number: transform it, or let it pass as it is? A gate $T$ between 0 and 1 gives the answer, and it is learned:

$$H = \tanh(x W_h^\top + b_h), \qquad T = \sigma(x W_t^\top + b_t), \qquad y = T \odot H + (1 - T) \odot x$$

Write two functions.

- `highway_layer(x, W_h, b_h, W_t, b_t)` is one layer for a batch. `x` is $(N, D)$, both matrices are $(D, D)$, both biases $(D,)$, and the result is $(N, D)$.
- `highway_stack(x, layers)` sends `x` through all layers, one after the other. `layers` is a list of tuples `(W_h, b_h, W_t, b_t)`. It returns the pair `(y, share)`: the output, $(N, D)$, and the part of the original input that has passed every gate, $(N, D)$:

$$\text{share} = \prod_l (1 - T_l)$$

$T_l$ is the gate of layer $l$, computed from what comes in *at this layer*.

### Example

Fifty layers with random weights. The only difference is the bias of the gates at the start.

```python
def layers(bias, D=20):
    rng = np.random.default_rng(0)
    draw = lambda: rng.normal(size=(D, D)) / np.sqrt(D)
    return [(draw(), np.zeros(D), draw(), np.full(D, bias)) for _ in range(50)]

x = np.random.default_rng(1).normal(size=(200, 20))
for bias in (0.0, -2.0, -4.0):
    y, share = highway_stack(x, layers(bias))
    alike = np.corrcoef(x.ravel(), y.ravel())[0, 1]
    print(f"bias {bias}: share {share.mean():.1g}, correlation {alike:.2f}")
```

```text output
bias 0.0: share 9e-16, correlation 0.05
bias -2.0: share 0.001, correlation 0.60
bias -4.0: share 0.3, correlation 0.98
```

With a bias of 0, the output has nothing to do with the input any more. With $-4$, one still recognizes it after fifty layers.

### Rules

- Every number has a gate of its own, so $\odot$ is the product number by number.
- For an empty list of layers, `y` equals `x`, and `share` is 1 everywhere.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: one gate for two things</summary>

`highway_stack` needs the gate of each layer as well as its output. Which part of the first function is worth a function of its own?

</details>

<details>
<summary>Hint 2: the order inside the loop</summary>

The gate of a layer looks at the input of this layer. When you have replaced `y` by the output already, it is too late.

</details>

## Theory

### A direct way through the network

Write out two layers, with $H_1, H_2$ for what they compute:

$$y = T_2 H_2 + (1 - T_2)\,T_1 H_1 + (1 - T_2)(1 - T_1)\, x$$

The input stands in the output with the factor $\prod (1 - T_l)$. The gradient has the same factor on its direct way back, next to all the ways that lead through the weights. In a plain network, this direct way does not exist.

### Why the gates start almost closed

With a bias of 0, a gate begins around 0.5, and after fifty layers $0.5^{50} \approx 10^{-15}$ is left. With a bias of $-4$, a gate is about $\sigma(-4) = 0.018$, and $0.982^{50} = 0.40$. The scores scatter around the bias, so the example shows a little less. Such a network begins as one that does nothing, and opens a gate where this lowers the loss.

## Explanation

The stack keeps two arrays: the signal and the running product. Both change in the same loop, and the gate is computed once for both.

The idea comes from the [LSTM](seq-rnn-lstm-cell-forward), whose gates let a memory pass through many steps. Here it goes through layers instead of time. The paper of 2015 trained networks with a hundred layers this way, when twenty were hard, and started the gates with biases between $-1$ and $-10$.

Some months later came the [residual block](vision-modern-residual-block), $y = x + F(x)$. It leaves both gates open for good. It has no gate to learn, and the input always passes with the factor 1. That was enough, and highway layers became rare. Gates have come back since in other places, such as [SwiGLU](txf-block-swiglu-ffn).

A layer can let its input pass only if input and output have the same length. For a change of the width, one puts a plain layer in between.

## Afterwards

<details>
<summary>What does the gate of a highway layer decide?</summary>

For each number, how much of the output is newly computed and how much is the input, unchanged. The two shares add up to 1.

</details>

<details>
<summary>Why do the gates of a deep highway network start with a negative bias?</summary>

Then they are nearly closed, and each layer passes on almost all of its input. Signal and gradient get through many layers from the first step on.

</details>

<details>
<summary>What does a residual block do differently?</summary>

It adds the input without any gate, $y = x + F(x)$. The input always passes with the factor 1, and there is nothing to learn about it.

</details>
