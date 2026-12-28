---
name: vision-history-dilated-conv
title: A filter with gaps sees further (dilated convolution)
tags: [deep-learning, computer-vision, convolution]
difficulty: Intermediate
---

## Statement

To label every pixel of a photo, a network must see far, or it cannot tell a gray road from a gray wall. Pooling gives it a wide view but makes the map small. A *dilated* convolution keeps the size. Its filter has gaps: with a dilation of $r$, its weights lie $r$ pixels apart. It sees further with the same number of weights.

Write two functions:

- `dilated_conv2d(image, kernel, dilation=1)` for one map, $(H, W)$, and one filter, $(k_H, k_W)$. There is no frame, so the result is $(H - r(k_H - 1),\; W - r(k_W - 1))$:

$$\text{out}_{ij} = \sum_{p, q} \text{kernel}_{pq} \cdot \text{image}_{i + r p,\; j + r q}$$

- `receptive_field(kernels, strides, dilations)` says how many pixels side by side one number depends on, from the first to the last, after layers with these sizes, steps and dilations. The three lists are as long as there are layers.

### Example

A single bright pixel goes through three layers with filters of three ones. What is left shows how often each place is used. First with the dilations 1, 2 and 4, then with 2 in each layer.

```python
pulse = np.zeros((1, 29))
pulse[0, 14] = 1
for dilations in ([1, 2, 4], [2, 2, 2]):
    x = pulse
    for r in dilations:
        x = dilated_conv2d(x, np.ones((1, 3)), r)
    field = receptive_field([3, 3, 3], [1, 1, 1], dilations)
    print(dilations, "sees", field, "pixels:")
    print("  ", *x[0].astype(int))
```

```text output
[1, 2, 4] sees 15 pixels:
   1 1 2 1 3 2 3 1 3 2 3 1 2 1 1
[2, 2, 2] sees 13 pixels:
   0 0 1 0 3 0 6 0 7 0 6 0 3 0 1 0 0
```

### Rules

- With a dilation of 1, it is the ordinary convolution. The filter is not turned around.
- The filter fits into the image at least once.
- With no layer, one number depends on one pixel.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: a window with gaps</summary>

A slice can have steps: `image[i : i + r * (kH - 1) + 1 : r, ...]` picks exactly the pixels that the filter looks at.

</details>

<details>
<summary>Hint 2: how much a layer adds</summary>

From the first to the last weight, a filter spans $r (k - 1)$ steps. How many pixels of the image one step is depends on the strides of all layers before: it is their product.

</details>

## Theory

### How the view grows

Let $j$ be the distance in the image between two neighbors on the current map. At the start it is 1, and each layer with stride $s$ multiplies it by $s$. A layer with a filter of size $k$ and dilation $r$ reaches over $r(k-1)$ such distances. So

$$\text{field} = 1 + \sum_l r_l\, (k_l - 1) \prod_{m < l} s_m$$

With ordinary layers of 3 by 3, the view grows by 2 with each layer. If the dilation doubles in each layer, $1, 2, 4, 8, \dots$, then $L$ layers see $1 + 2(1 + 2 + \dots + 2^{L-1}) = 2^{L+1} - 1$ pixels. Ten layers see 2,047 instead of 21.

## Explanation

The second line of the output shows the trap. With the same dilation in every layer, only every second pixel is ever used. The neighbors on the map look at completely different pixels, as if there were several networks that never talk to each other. This shows up in the results as a grid. With 1, 2 and 4, every pixel within the view is used at least once.

The rule behind it: a layer should close the gaps that the later ones leave. Doubling from 1 does that for filters of 3. In practice, one mixes dilations such as 1, 2 and 5, or ends with some ordinary layers.

The computation costs as much as an ordinary convolution with the same number of weights. But the map stays large, and that costs memory in all layers that follow.

The same idea works along time. WaveNet makes sound with dilations of 1, 2, 4 up to 512, and reaches [back into the past](research-tcn-causal-conv1d) for a long way with few layers.

## Afterwards

<details>
<summary>How far does a filter of size 3 with dilation 4 reach?</summary>

Over 9 pixels, from the first to the last. It looks at three of them.

</details>

<details>
<summary>What goes wrong if all layers have the dilation 2?</summary>

Every number depends only on every second pixel. The rest within its view is never looked at, and the results show the pattern of a grid.

</details>

<details>
<summary>What is the advantage over pooling?</summary>

The map keeps its size, so the exact place of each pixel is not lost. This matters if every pixel should get a label.

</details>
