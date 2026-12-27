---
name: dl-activation-swish
title: "SiLU: two ways for the gradient"
tags: [deep-learning, activations]
difficulty: Intermediate
---

## Statement

SiLU, also called Swish, lets each input decide how much of itself passes: it multiplies `x` by the sigmoid of `x`. It sits in the feed-forward blocks of Llama. What makes it worth writing is that `x` is used twice, so on the way back two gradients arrive at it.

```text
x ───┬──────────────────────▶ multiply ──▶ y
     │                           ▲
     └──▶ sigmoid ──▶ gate ──────┘
```

**Forward.** `swish_forward(x)` returns, element by element,

$$y = x \cdot \sigma(x)$$

**Backward.** `swish_backward(grad_output, x)` gets $\partial L / \partial y$ and the input $x$. It follows both ways from $y$ back to $x$, and adds up what arrives.

You have written the sigmoid in [an earlier problem](dl-activation-sigmoid). The starter brings `sigmoid_forward(x)` and `sigmoid_backward(grad_output, output)` along. No other formula for a slope is needed.

### Example

For -1 the slope is small, because the two ways nearly cancel. For 2 it is larger than 1.

```python
x = np.array([-1.0, 0.0, 2.0])
print(swish_forward(x).round(4))
print(swish_backward(np.ones(3), x).round(4))
```

```text output
[-0.2689  0.      1.7616]
[0.0723 0.5    1.0908]
```

### Rules

- `x` may have any shape and any size. Large inputs do not overflow.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: one multiplication</summary>

The last step is $y = x \cdot \text{gate}$. If both factors were separate inputs, what would be the gradient for each of them?

</details>

<details>
<summary>Hint 2: further back through the gate</summary>

The gradient for the gate has not arrived at `x` yet. It is the gradient for the output of a sigmoid. Which function takes exactly that, and gives the gradient for the sigmoid's input?

</details>

<details>
<summary>Hint 3: where the ways meet</summary>

When `x` changes a little, `y` changes through both ways at once, and the two changes add up. So do the two gradients.

</details>

## Theory

### Why gradients add up

Let $y = x \cdot g$ with $g = \sigma(x)$. A small change $dx$ reaches $y$ directly, as $g\, dx$, and through the gate, as $x\, dg = x\, \sigma'(x)\, dx$. Both happen together:

$$dy = \big( \sigma(x) + x\, \sigma'(x) \big)\, dx$$

This is the product rule, seen as a sum over ways. It holds in every network: whatever is used in several places gets the sum of the gradients from all of them. A weight that is applied to 32 examples, a residual connection, and an embedding that is also the output layer all follow the same rule. It is the reason why PyTorch adds to `.grad` in place of overwriting it.

## Explanation

The code mirrors the picture. The direct way brings `grad_output * gate`. The other brings `grad_output * x` to the gate, and `sigmoid_backward` carries it on to `x`. This is how an autograd engine works: each step knows its own small rule, and no formula for the whole is ever written down.

Leaving out one of the ways gives a gradient that is almost right for large positive inputs, where the gate is open and hardly moves. It goes unnoticed until you compare it with a measured slope.

SiLU falls until about $x = -1.28$, where it is $-0.28$, and rises from there. PyTorch has it as `torch.nn.functional.silu`.

## Afterwards

<details>
<summary>A value is used in two places of a network. What is its gradient?</summary>

The sum of the gradients that come back from both places.

</details>

<details>
<summary>What is the slope of $x \cdot \sigma(x)$?</summary>

$\sigma(x) + x\, \sigma(x)\,(1 - \sigma(x))$: one part from `x` as a factor, one through the gate.

</details>

<details>
<summary>Why does PyTorch add to `.grad` rather than overwrite it, and what do you have to do because of that?</summary>

A weight can be used in several places, and their gradients have to be added up. So the sum also runs on from one step to the next, unless you call `optimizer.zero_grad()`.

</details>
