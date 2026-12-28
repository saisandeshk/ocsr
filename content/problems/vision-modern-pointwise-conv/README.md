---
name: vision-modern-pointwise-conv
title: Mix the maps, pixel by pixel (convolution of 1 by 1)
tags: [deep-learning, computer-vision, convolution]
difficulty: Beginner
---

## Statement

A filter of 1 by 1 pixels sounds like a joke: it sees no neighbor and finds no edge. But a pixel of a feature map is not one number. It is a list, one number for each map, and the filter combines this list into a new number. With $C_\text{out}$ filters, each pixel gets a new list. This is a small linear layer that is applied at every place.

Write `pointwise_conv(x, kernel)`. `x` is $(C_\text{in}, H, W)$, `kernel` is $(C_\text{out}, C_\text{in}, 1, 1)$, and the result is $(C_\text{out}, H, W)$:

$$\text{out}_{o, i, j} = \sum_{c} \text{kernel}_{o, c, 0, 0} \cdot x_{c, i, j}$$

Do it with one matrix product, without a loop over pixels or maps.

### Example

A picture of 2 by 3 pixels with the colors red, green and blue. The first filter computes the brightness as the eye sees it, the second asks how much more red than green there is.

```python
red = [[1.0, 1.0, 0.0], [0.0, 0.0, 1.0]]
green = [[0.0, 1.0, 1.0], [0.0, 0.0, 1.0]]
blue = [[0.0, 0.0, 0.0], [1.0, 0.0, 1.0]]
x = np.array([red, green, blue])
kernel = np.array([[0.299, 0.587, 0.114], [1.0, -1.0, 0.0]])[:, :, None, None]
print(pointwise_conv(x, kernel))
```

```text output
[[[ 0.299  0.886  0.587]
  [ 0.114  0.     1.   ]]

 [[ 1.     0.    -1.   ]
  [ 0.     0.     0.   ]]]
```

### Rules

- There is no bias and no activation.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: a picture as a table</summary>

`x.reshape(C_in, H * W)` has one pixel in each column. What does a matrix $(C_\text{out}, C_\text{in})$ do if it is multiplied from the left?

</details>

<details>
<summary>Hint 2: the kernel as a matrix</summary>

The last two axes of the kernel have the length 1. `kernel[:, :, 0, 0]` or `kernel.reshape(C_out, C_in)` removes them.

</details>

## Explanation

The main use is to change the number of maps, and so the price of what comes next. A convolution of 3 by 3 from 256 to 256 maps has 589,824 weights. If one first mixes the 256 maps down to 64, convolves these, and mixes back up to 256, it is $16{,}384 + 36{,}864 + 16{,}384 = 69{,}632$, less than an eighth. This *bottleneck* is in [ResNet](research-resnet-depth-count) and in [GoogLeNet](vision-inception-module).

The second use is to join what was kept apart. If each map has a filter of its own, no map knows of the others, until [a pointwise convolution](vision-modern-depthwise-separable) mixes them.

Two of them without anything between are only one: a matrix times a matrix is a matrix. With a ReLU between them, every pixel goes through a small network. This is the idea of [Network in Network](vision-network-in-network), where these filters come from.

A transformer has the same part. Its feed-forward layer treats every token alike and by itself, so on a grid of tokens it is two convolutions of 1 by 1.

## Afterwards

<details>
<summary>What does a filter of 1 by 1 look at, and what not?</summary>

At all maps of one pixel. It never sees a neighbor, so it cannot find an edge or any other pattern in space.

</details>

<details>
<summary>What is a bottleneck?</summary>

A 1 by 1 convolution that reduces the number of maps, an expensive convolution on these few maps, and another 1 by 1 convolution that brings the number back up.

</details>

<details>
<summary>How many weights does a pointwise convolution from 128 to 64 maps have?</summary>

$128 \cdot 64 = 8192$, and 64 more with a bias. The size of the picture plays no part.

</details>
