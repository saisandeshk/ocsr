---
name: vision-conv-multi-channel
title: One filter for all colors
tags: [deep-learning, computer-vision, convolution]
difficulty: Beginner
---

## Statement

A color image has three layers: how much red, green and blue there is at each pixel. A filter that is to find a red ball needs to look at all three at the same place. So it has three layers as well, one for each color, each with weights of its own. All products are added up into *one* number.

```text
image (3, H, W)          filter (3, 3, 3)
  red    [ ... ]    *      [ ... ]  \
  green  [ ... ]    *      [ ... ]   +-->  one number at each place
  blue   [ ... ]    *      [ ... ]  /
```

Write `conv2d_multi_channel(image, kernel)`. `image` has the shape $(C, H, W)$ and `kernel` $(C, k_H, k_W)$. The result has no axis for the colors any more: $(H - k_H + 1,\ W - k_W + 1)$. The starter brings `conv2d_single_filter(image, kernel)` along.

### Example

A red point and a gray point. A filter that takes red as good and green and blue as bad finds the first and ignores the second.

```python
image = np.zeros((3, 2, 3))
image[0, 0, 0] = 1.0        # red only
image[:, 1, 2] = 1.0        # all three: gray
red = np.array([1.0, -0.5, -0.5]).reshape(3, 1, 1)
print(conv2d_multi_channel(image, red))
```

```text output
[[1. 0. 0.]
 [0. 0. 0.]]
```

### Rules

- The number of layers of the image and of the filter must be equal. Otherwise raise a `ValueError`.
- $C$ can be any number, not only 3.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: layer by layer</summary>

What does the convolution of one layer of the image with the same layer of the filter give? You have this function already. What happens to the $C$ results?

</details>

## Theory

### Why add up and not keep apart?

Only the sum can say "red *and not* blue". If each layer stayed by itself, the network would know at this point how red and how blue it is, but nobody would have compared the two. The sum over the layers is a linear layer over the colors, done at each pixel.

There is a kind of convolution that keeps the layers apart, the [depthwise](vision-modern-depthwise-separable) one. It is much cheaper, and it needs a second step in which the layers are mixed.

### Deeper layers

After the first layer of a network there are no colors any more, but maps such as "edge from lower left to upper right" or "something round". There may be 64 or 512 of them. For the next filter it is the same as with the colors: it has a layer of weights for each of the maps, and so it can look for "round *and* with an edge on the right".

## Explanation

`zip` with `strict=True` would raise an error for different numbers of layers. Checking before is clearer, because one can say what is wrong. Without any check, an image with 4 layers and a filter with 3 would silently ignore the fourth, which says how transparent each pixel is in many files.

In one step, without the loop: put a window of the shape $(C, k_H, k_W)$ at each place, multiply, and add up over all three axes. This is the same sum in another order.

PyTorch keeps the layers in front, $(C, H, W)$. Images from files usually come as $(H, W, C)$, and need `image.transpose(2, 0, 1)`.

## Afterwards

<details>
<summary>A filter runs over an image with 3 layers. How many layers has the result?</summary>

One. The filter has three layers of its own, and all products at a place are added up.

</details>

<details>
<summary>How many weights has one filter of 3 by 3 behind a layer with 64 maps?</summary>

$64 \cdot 3 \cdot 3 = 576$, and usually a bias.

</details>
