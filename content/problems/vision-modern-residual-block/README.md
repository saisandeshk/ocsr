---
name: vision-modern-residual-block
title: A way around the layer
tags: [deep-learning, computer-vision, residual-connections]
difficulty: Intermediate
---

## Statement

In 2015, networks with 56 layers did worse than those with 20, on the *training* data too. That was strange: the additional layers could have done nothing and passed their input on, and the result would have been the same. Apparently, "do nothing" is hard to learn for a stack of convolutions.

The way out is one plus sign. The layer computes only what is to be *changed*, and its input is added to that. If its weights are 0, the input comes out as it was. Doing nothing is now the simplest thing of all.

```text
x ---+---> [ frame of 1 ] ---> [ conv 3x3 ] ---> (+) ---> ReLU ---> out
     |                                            ^
     +--------------------------------------------+
```

Write `residual_block(x, kernel)`. `x` has the shape $(C, H, W)$ and `kernel` $(C, C, 3, 3)$. Put a frame of one zero around each map, so that the convolution keeps the size, add `x`, and apply ReLU. The result has the shape of `x`.

The starter brings `conv2d_multi_filter(image, kernel)` and `relu_forward(x)` along.

### Example

With weights of 0, only the ReLU is left. With a small weight, a little is changed.

```python
x = np.array([[[1.0, -2.0], [3.0, 4.0]]])
nothing, little = np.zeros((1, 1, 3, 3)), np.zeros((1, 1, 3, 3))
little[0, 0, 1, 1] = 0.1
print(residual_block(x, nothing)[0])
print(residual_block(x, little)[0])
```

```text output
[[1. 0.]
 [3. 4.]]
[[1.1 0. ]
 [3.3 4.4]]
```

### Rules

- The ReLU comes after the plus, not before.
- The number of maps and their size stay as they are.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: the frame</summary>

`np.pad(x, ((0, 0), (1, 1), (1, 1)))` puts zeros around the height and the width. Why must the first axis get none?

</details>

<details>
<summary>Hint 2: only equal shapes can be added</summary>

Which shape does the convolution give without the frame, and which with it?

</details>

## Theory

### What the plus does on the way back

For $y = x + F(x)$, the derivative is $1 + F'(x)$. The 1 is the point. In a stack of ordinary layers, the gradient is multiplied by the derivative of each layer. If these are a little below 1, there is nothing left after fifty layers. Here every layer lets the gradient through as it is and adds something of its own. The first layers of a network with 152 layers learn as well as those of one with 20.

### Many short ways

Multiply out two blocks: $x + F(x) + G(x + F(x))$. There is a way around both, one through each, and one through both. A network with $n$ blocks holds $2^n$ ways, most of them of middling length. This is why one can remove a block from a trained network and it still works almost as well, which would destroy an ordinary one.

## Explanation

The order matters. If the ReLU came before the plus, the block could only ever *add*, since $F(x)$ would never be negative, and the values would grow from block to block.

`np.pad` without a pair for the first axis would add an empty map in front and one behind, and the convolution would stop with an error or, worse, fit.

The original block has two convolutions with a normalization behind each, and its place for the ReLU is the one used here. Later versions put normalization and ReLU *before* the convolutions, so that nothing at all stands in the way around. Transformers use the same plus twice in each block.

If the number of maps changes, `x` does not fit any more. Then the way around gets a convolution of 1 by 1.

## Afterwards

<details>
<summary>What does a residual block compute, and what happens if all of its weights are 0?</summary>

$x + F(x)$: the layer computes only the change. With weights of 0, the input comes out as it was.

</details>

<details>
<summary>Why can a network with residual connections be so much deeper?</summary>

The derivative of $x + F(x)$ is $1 + F'(x)$. The gradient gets through each layer by way of the 1 and does not shrink to nothing.

</details>
