---
name: vision-modern-depthwise-separable
title: Look first, then mix
tags: [deep-learning, computer-vision, convolution, efficiency]
difficulty: Intermediate
---

## Statement

A convolution does two things in one step. It looks at the neighborhood of a pixel, and it mixes the maps. For 128 filters of 3 by 3 on 128 maps this takes 147,456 weights. Networks for phones divide it into two steps, and get by with a ninth of the work:

1. *Depthwise*: each map gets one filter of its own, and nothing is mixed. $C$ maps go in, $C$ come out.
2. *Pointwise*: a convolution of 1 by 1 mixes the maps at each pixel, and does not look at any neighbor.

Write `depthwise_separable_conv2d(x, depthwise_kernel, pointwise_kernel)`.

| | shape |
| --- | --- |
| `x` | $(C_\text{in}, H, W)$ |
| `depthwise_kernel` | $(C_\text{in}, 1, k_H, k_W)$: one filter for each map |
| `pointwise_kernel` | $(C_\text{out}, C_\text{in}, 1, 1)$ |
| result | $(C_\text{out},\ H - k_H + 1,\ W - k_W + 1)$ |

The starter brings `conv2d_single_filter(image, kernel)` for one map and one filter, and `pointwise_conv(x, kernel)`.

### Example

The first step blurs the first map and leaves the second. The second step takes their difference.

```python
x = np.stack([np.arange(9.0).reshape(3, 3), np.ones((3, 3))])
blur, middle = np.full((2, 2), 0.25), np.array([[1.0, 0.0], [0.0, 0.0]])
depthwise = np.stack([blur, middle])[:, None]
pointwise = np.array([[1.0, -1.0]])[:, :, None, None]
print(depthwise_separable_conv2d(x, depthwise, pointwise))
```

```text output
[[[1. 2.]
  [4. 5.]]]
```

### Rules

- In the first step, no map influences another.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: one filter for each map</summary>

Map $c$ goes with `depthwise_kernel[c]`. This has the shape $(1, k_H, k_W)$, and `conv2d_single_filter` wants $(k_H, k_W)$.

</details>

<details>
<summary>Hint 2: what goes into the second step</summary>

The $C_\text{in}$ results have to be one array again, with the maps in front.

</details>

## Theory

### Counting

An ordinary convolution has $C_\text{out} \cdot C_\text{in} \cdot k^2$ weights. The two steps have $C_\text{in} \cdot k^2 + C_\text{out} \cdot C_\text{in}$. The quotient is

$$\frac{1}{C_\text{out}} + \frac{1}{k^2}$$

For 128 maps and $k = 3$ this is 0.119, about a ninth. The work shrinks by the same factor, since both numbers are multiplied with the places. For $k = 7$ it is about a twenty-eighth, and large filters become affordable.

### What is lost

The ordinary filter can answer to "red on the left *and* blue on the right". The two steps cannot do this in one go: when the maps are mixed, the neighborhood has been summed up already, in the same way for every output. Two such layers in a row can. With many maps, the difference in quality is small, and with the weights that were saved one can build a deeper network.

## Explanation

The second step does most of the work: here $128 \cdot 128 = 16{,}384$ weights against 1,152 for the first. This is why later designs put the few, large filters where they cost least.

In PyTorch, the first step is `nn.Conv2d(C, C, 3, groups=C)`. `groups` divides the maps into groups that know nothing of each other, and with as many groups as maps, each is alone. Then `nn.Conv2d(C, C_out, 1)` follows.

The pattern "look at the neighbors, then mix the features" has been found again in transformers. Attention mixes the places, and the feed-forward layer mixes the features at each place.

## Afterwards

<details>
<summary>Into which two steps is a depthwise separable convolution divided?</summary>

Each map gets a small filter of its own, without any mixing. Then a convolution of 1 by 1 mixes the maps at each pixel.

</details>

<details>
<summary>About how much work does it save for filters of 3 by 3 and many maps?</summary>

It needs about a ninth, $1 / k^2$, plus a little for the second step.

</details>
