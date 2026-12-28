---
name: vision-conv-multi-filter
title: Many filters, many maps
tags: [deep-learning, computer-vision, convolution]
difficulty: Beginner
---

## Statement

One filter finds one thing, such as upright edges. A layer of a network has many filters, and each looks at the whole image for something else. Each gives a map that says where it has found it. The maps are stacked and are the input for the next layer, which looks for combinations.

Write `conv2d_multi_filter(image, kernel)`.

| | shape |
| --- | --- |
| `image` | $(C_\text{in}, H, W)$ |
| `kernel` | $(C_\text{out}, C_\text{in}, k_H, k_W)$: one filter for each map of the result |
| result | $(C_\text{out},\ H - k_H + 1,\ W - k_W + 1)$ |

The starter brings `conv2d_multi_channel(image, kernel)` along, the convolution with a single filter.

### Example

One gray image and two filters, for upright and for level edges.

```python
image = np.zeros((1, 4, 4))
image[0, 2:, :] = 1.0
upright = np.array([[-1.0, 1.0], [-1.0, 1.0]])
maps = conv2d_multi_filter(image, np.stack([upright, upright.T])[:, None])
print(maps.shape)
print(maps[0])
print(maps[1])
```

```text output
(2, 3, 3)
[[0. 0. 0.]
 [0. 0. 0.]
 [0. 0. 0.]]
[[0. 0. 0.]
 [2. 2. 2.]
 [0. 0. 0.]]
```

### Rules

- The number of maps in the result is the number of filters, whatever the number of layers in the image.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: one at a time</summary>

`kernel[f]` is the filter $f$, with the shape that `conv2d_multi_channel` wants. What do you do with the results?

</details>

## Theory

### Reading the shape of a kernel

$(C_\text{out}, C_\text{in}, k_H, k_W)$ says everything about a layer. $C_\text{in}$ has to fit to the maps that come in. $C_\text{out}$ is the number of maps that go out, and the next layer has to fit to it. The product of all four is the number of weights: 64 filters of 3 by 3 on 3 colors have $64 \cdot 3 \cdot 9 = 1{,}728$, and 128 filters on these 64 maps have 73,728.

The number of weights does not depend on the size of the image. The work does: every filter is computed at each place. So the first layers of a network, with their large maps, have few weights and much of the work, and the last ones the opposite.

### Compared with a linear layer

A linear layer from an image of 3 by 224 by 224 to maps of 64 by 224 by 224 would have half a trillion weights. The convolution leaves out nearly all of them, because it knows two things about images: what matters lies close together, and it can lie anywhere.

## Explanation

`np.stack` puts the maps in front, in the order of the filters. This is PyTorch's order as well, and there a batch comes before it: $(N, C, H, W)$.

Three loops in Python are hidden here: over the filters, the layers and the places. For small images this is fine, and for learning it is good to have it so. The [version with a matrix product](vision-conv-im2col) does everything at once.

## Afterwards

<details>
<summary>What do the four numbers in the shape of a kernel, (64, 3, 7, 7), mean?</summary>

64 filters, each with 3 layers of weights for the 3 layers of the input, 7 pixels high and 7 wide.

</details>

<details>
<summary>How many weights has a layer with 128 filters of 3 by 3 behind a layer with 64 maps?</summary>

$128 \cdot 64 \cdot 9 = 73{,}728$, plus 128 for the biases. The size of the image does not matter.

</details>
