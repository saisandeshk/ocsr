---
name: vision-cnn-one-block
title: One block of a CNN, and the shape that comes out
tags: [deep-learning, computer-vision, cnn]
difficulty: Beginner
---

## Statement

A convolutional network repeats one block. A convolution looks for small patterns, ReLU keeps the places where a pattern was found, and max pooling keeps the strongest answer in each small area. You have the three parts, so what remains is to join them, and to know which shape comes out before you compute anything. Everybody who builds such a network does this arithmetic all the time.

**The block.** `cnn_block(image, kernel, pool_size=2)`

| | shape |
| --- | --- |
| `image` | `(C, H, W)` |
| `kernel` | `(F, C, kH, kW)`: `F` filters, each with a pattern for every channel |
| result | `(F, H', W')` |

**The shape.** `block_shape(image_shape, kernel_shape, pool_size=2)` returns the tuple `(F, H', W')` for these two shapes, without computing the block.

```text
(C, H, W) ──▶ convolution ──▶ ReLU ──▶ max pooling ──▶ (F, H', W')
              no padding               pool_size x pool_size,
                                       side by side
```

The starter brings `conv2d_multi_filter(image, kernel)`, `relu_forward(x)` and `max_pool2d(image, kernel_size)` along. The last one pools all maps of a `(C, H, W)` at once. If the areas of the pooling do not divide the map evenly, the rest at the right and at the bottom is left out.

### Example

The left part of the image is dark, the rest is bright. The first filter answers where dark turns into bright, from left to right. The second looks for the opposite, and finds nothing.

```python
image = np.array([[[0.0, 0.0, 1.0, 1.0, 1.0]] * 5])
edge = np.array([[-1.0, 1.0], [-1.0, 1.0]])
kernel = np.array([[edge], [-edge]])
print(block_shape(image.shape, kernel.shape))
print(cnn_block(image, kernel))
```

```text output
(2, 2, 2)
[[[2. 0.]
  [2. 0.]]

 [[0. 0.]
  [0. 0.]]]
```

### Rules

- `block_shape` raises a `ValueError` if the channels of image and kernel differ, or if nothing is left in height or width.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: how often a pattern fits</summary>

Write down a row of 5 pixels and move a pattern of 2 along it. At how many places can it stand? How many are there for `W` pixels and a pattern of `k`?

</details>

<details>
<summary>Hint 2: how often an area fits</summary>

The areas of the pooling lie side by side, without overlap. How many areas of 2 fit into a row of 5, if a rest may be left over?

</details>

<details>
<summary>Hint 3: when nothing is left</summary>

A pattern larger than the image has no place, and neither has an area larger than the map behind the convolution. What does your formula return in these cases?

</details>

## Theory

### The arithmetic of the shapes

A pattern of length $k$ starts at the positions $0$ to $W - k$, which makes $W - k + 1$ places. Areas of length $p$ side by side need $p$ places each:

$$W' = \left\lfloor \frac{W - k + 1}{p} \right\rfloor$$

The height works the same way. The number of channels has nothing to do with the size of the image: it is the number of filters. Since each filter adds up over all channels of the image, `C` disappears.

## Explanation

The block is the three calls in a row. The shape is worth a function of its own because the network needs it before it has seen an image: the next block has to know its channels, and the last layer the number of its inputs.

ReLU and max pooling may be exchanged here. The largest number of an area, cut off at 0, is the same as the largest of the numbers cut off at 0. Pooling first means fewer numbers for ReLU. With average pooling the order matters, because negative numbers would pull the mean down.

In PyTorch this is `nn.Conv2d(C, F, k)`, `nn.ReLU()`, `nn.MaxPool2d(2)`. Newer networks often leave out the pooling and move the convolution in steps of 2.

## Afterwards

<details>
<summary>An image of 32 by 32 goes through a convolution with 5 by 5 patterns, without padding, and a pooling of 2. What size comes out?</summary>

14 by 14: $32 - 5 + 1 = 28$, and half of that.

</details>

<details>
<summary>What decides the number of channels that come out of a convolution?</summary>

The number of filters. Each filter adds up over all channels that go in, and gives one map.

</details>

<details>
<summary>Does it matter whether ReLU comes before or after the pooling?</summary>

Not for max pooling, where both orders give the same numbers. For average pooling it does.

</details>
