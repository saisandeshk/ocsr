---
name: dl-training-group-norm
title: "Group norm: each image on its own"
tags: [deep-learning, normalization]
difficulty: Intermediate
---

## Statement

Batch normalization takes mean and variance over the images of a batch. With two large images on a graphics card, these are poor estimates, and an image comes out differently depending on its neighbor. Group normalization asks only the image itself. It divides its channels into groups, and gives every group mean 0 and variance 1. The U-Net of Stable Diffusion uses it throughout.

Write `group_norm(x, num_groups, gamma, beta, eps=1e-5)`.

| | shape |
| --- | --- |
| `x` | `(N, C, ...)`: images, channels, and any further axes |
| `gamma`, `beta` | `(C,)` |
| result | that of `x` |

For each image and each group of `C / num_groups` channels next to each other, take one mean $\mu$ and one variance $\sigma^2$, over all the numbers of the group. Then

$$y = \gamma \cdot \frac{x - \mu}{\sqrt{\sigma^2 + \varepsilon}} + \beta$$

where every channel has its own $\gamma$ and $\beta$, which are learned.

```text
one image, 6 channels, num_groups = 2

channel    0   1   2  │  3   4   5
          └─ μ₁, σ₁ ─┘ └─ μ₂, σ₂ ─┘
           γ₀  γ₁  γ₂    γ₃  γ₄  γ₅
```

### Example

One image with four channels in two groups. The second group has numbers ten times as large, and comes out the same.

```python
x = np.array([[1.0, 3.0, 10.0, 30.0]])
print(group_norm(x, 2, np.ones(4), np.zeros(4)).round(3))
print(group_norm(x, 2, np.array([1, 1, 5, 5]), np.zeros(4)).round(3))
```

```text output
[[-1.  1. -1.  1.]]
[[-1.  1. -5.  5.]]
```

### Rules

- The variance is the mean of the squared distances: divide by the number of elements, not by one less.
- $\varepsilon$ stands inside the root.
- Raise a `ValueError` if `num_groups` does not divide `C`, or if `gamma` or `beta` does not have the shape `(C,)`.
- `x` may have any number of axes after the channels, none included. It stays as it was.

### Hints

<details>
<summary>Hint 1: make the groups an axis</summary>

The channels of a group lie next to each other. In which shape does the group have an axis of its own, so that everything that belongs together lies behind it?

</details>

<details>
<summary>Hint 2: one row for each group</summary>

With `(N, groups, everything else)`, mean and variance are taken over a single axis, whatever shape the images have. `reshape` finds the last length by itself if you give it -1.

</details>

<details>
<summary>Hint 3: back to channels</summary>

`gamma` belongs to channels, so return to the shape of `x` first. To line up with axis 1, `(C,)` needs an axis of length 1 for each axis that comes after the channels.

</details>

## Theory

### One recipe, four layers

All the common normalizations subtract a mean and divide by a deviation. They differ only in which numbers they ask, for `x` of shape `(N, C, H, W)`:

| layer | mean over | groups |
| --- | --- | --- |
| batch norm | images, height, width | |
| layer norm | channels, height, width | 1 |
| instance norm | height, width | `C` |
| group norm | some channels, height, width | between |

The last three never look across images. So they give the same result for a batch of one as for a batch of a hundred, and the same in training as in use, with no running averages to keep.

## Explanation

`reshape` to `(N, num_groups, -1)` puts everything that shares a mean into one row, so that the statistics need one axis and the code does not care whether there is a height and a width.

The check of the groups cannot be left to `reshape`. With 6 channels of 2 numbers each, 4 groups are 4 rows of 3 numbers. That fits, and cuts channels in half.

`gamma` and `beta` are applied after the shape of `x` is back, because each channel has its own. Lined up with the groups instead, they would still have a shape that fits when there are as many groups as channels.

`torch.nn.GroupNorm(32, 256)` takes the number of groups first and the number of channels second. In a transformer, `LayerNorm` is different from group norm with one group: it normalizes each token over its features and does not mix the tokens.

## Afterwards

<details>
<summary>Over which numbers does group norm take one mean?</summary>

Over the channels of one group and all positions, within a single image.

</details>

<details>
<summary>When would you prefer it to batch norm?</summary>

When batches are small, or when one example must not depend on the others. Its result is the same for every batch size, and the same in training and in use.

</details>

<details>
<summary>Which layers do you get with one group, and with as many groups as channels?</summary>

Layer norm over the whole image, and instance norm.

</details>
