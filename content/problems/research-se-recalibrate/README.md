---
name: research-se-recalibrate
title: Turn maps up and down, picture by picture (squeeze and excitation)
tags: [deep-learning, computer-vision, attention]
difficulty: Intermediate
---

## Statement

A convolution mixes its maps with fixed weights, the same for every picture. But a map that finds green leaves is useful in a forest and noise in a kitchen. A *squeeze-and-excitation* block looks at the whole picture once and then gives every map a volume between 0 and 1.

`x` is $(C, H, W)$. Write three functions:

- `squeeze(x)` returns the mean of each map, $(C,)$.
- `excite(s, W1, W2)` turns these means `s` into the volumes, $(C,)$. `W1`, $(C/r, C)$, and `W2`, $(C, C/r)$, are the weights of a small network with a ReLU, and $\sigma(x) = \frac{1}{1 + e^{-x}}$:

$$g = \sigma\big(W_2 \cdot \text{ReLU}(W_1 s)\big)$$

- `recalibrate(x, W1, W2)` does everything: it returns the maps, each multiplied by its volume, $(C, H, W)$.

### Example

Map 0 shows how bright each place is, map 1 finds something by its color, and map 2 finds the same by its warmth. In the dark, colors are worthless. The weights are set by hand: the first number inside of the network grows if it is bright, and the second is always on, through map 3, which is 1 everywhere.

```python
W1 = np.array([[10.0, 0, 0, 0], [0, 0, 0, 1]])
W2 = np.array([[0.0, 0], [2, -4], [-2, 4], [0, 0]])
rng = np.random.default_rng(0)
for name, light in (("day", 0.8), ("night", 0.1)):
    x = np.stack([rng.uniform(0, 2 * light, (4, 4)), rng.normal(size=(4, 4)),
                  rng.normal(size=(4, 4)), np.ones((4, 4))])
    print(name, "volumes", excite(squeeze(x), W1, W2).round(2))
print("weights for 512 maps, r = 16:", f"{2 * 512 * 512 // 16:,}")
```

```text output
day volumes [0.5 1.  0.  0.5]
night volumes [0.5  0.08 0.92 0.5 ]
weights for 512 maps, r = 16: 32,768
```

### Rules

- The same volume counts for all places of a map.
- There are no biases.
- Large numbers inside of $\sigma$ can appear, up to 1,000 in both directions, without a warning.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: one number for each map</summary>

The volumes are $(C,)$ and the maps $(C, H, W)$. `g[:, None, None]` makes them fit.

</details>

<details>
<summary>Hint 2: a sigmoid that does not overflow</summary>

$\frac{1}{1 + e^{-x}} = e^{-\ln(1 + e^{-x})}$, and `np.logaddexp(0, -x)` computes the logarithm safely.

</details>

## Explanation

Each part has a reason. The mean is needed because a convolution sees only a small window. Whether it is day or night is a question about the whole picture, and the mean over all places is the shortest answer. The network between the means and the volumes must be able to combine maps: "color is useful if it is bright". It has a narrow middle, $C/r$ with $r = 16$ for example, to save weights and to keep it from learning by heart.

The sigmoid allows several maps to be loud at the same time. With a softmax, the maps would compete, and one loud map would silence the others.

The volumes depend on the picture. So the network can use other features for each picture, although all weights are fixed. This is an early form of attention, over maps instead of places. In a [transformer](seq-attention-scaled-dot-product), every place asks its own question. Here, the whole picture asks once.

The price is small. In a ResNet-50, the blocks add less than 1% to the multiplications and about 10% to the weights. In the competition of 2017 they lowered the error by a quarter against the year before. They are still found in [EfficientNet](vision-history-efficientnet-compound-scaling) and many networks for phones.

## Afterwards

<details>
<summary>Why does the block take the mean over the whole map first?</summary>

A convolution knows only its window. The mean tells the block something about the whole picture, and the volumes can depend on that.

</details>

<details>
<summary>Why a sigmoid and not a softmax?</summary>

Several maps can be useful at once. A softmax would make them share a total of 1, so that each loud map makes the others quiet.

</details>

<details>
<summary>What is different for each picture, and what is always the same?</summary>

The volumes are different, because they are computed from the picture. The weights of the small network and of the convolutions are the same.

</details>
