---
name: dl-training-instance-norm
title: "Instance norm: taking the style out, and putting another in"
tags: [deep-learning, normalization]
difficulty: Intermediate
---

## Statement

Inside a convolutional network, each channel is a map that says where in the image something was found. Its mean and its spread say little about where, and much about the look: contrast, brightness, color. Instance normalization removes both, for every channel of every image. Give the channel the mean and the spread of another image, and you have the core of a fast method for style transfer.

**Normalize.** `instance_norm(x, gamma, beta, eps=1e-5)` takes `x` of shape `(N, C, H, W)`. For every image and every channel, $\mu$ and $\sigma^2$ are the mean and the variance over all positions:

$$y = \gamma \cdot \frac{x - \mu}{\sqrt{\sigma^2 + \varepsilon}} + \beta$$

`gamma` and `beta` have the shape `(C,)`, the same for all images, or `(N, C)`, for each image its own.

**Transfer.** `adain(content, style, eps=1e-5)` returns `content` with the look of `style`: every channel gets the mean $\mu$ and the deviation $\sqrt{\sigma^2 + \varepsilon}$ of the same channel in the style image. Both have `N` images and `C` channels, but may differ in height and width. The result has the shape of `content`.

### Example

One image with one channel. The content has mean 2 and deviation 1, the style has mean 20 and deviation 10. The pattern stays, the numbers are new.

```python
content = np.array([[[[1.0, 3.0], [3.0, 1.0]]]])
style = np.array([[[[10.0, 30.0]]]])
print(instance_norm(content, np.ones(1), np.zeros(1)).round(3)[0, 0])
print(adain(content, style).round(3)[0, 0])
```

```text output
[[-1.  1.]
 [ 1. -1.]]
[[10. 30.]
 [30. 10.]]
```

### Rules

- The variance divides by the number of positions, not by one less.
- `instance_norm` raises a `ValueError` if the last length of `gamma` or `beta` is not `C`.
- `x` may have any number of axes after the channels.
- Write it without a loop. Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: which axes</summary>

One mean for each image and each channel: which axes of `(N, C, H, W)` remain, and which go? With `keepdims`, the result can be subtracted right away.

</details>

<details>
<summary>Hint 2: lining up gamma</summary>

`(C,)` and `(N, C)` both end in the channels, but in `x` the height and the width come after them. What do you have to add to the shape of `gamma`?

</details>

<details>
<summary>Hint 3: transfer is a normalization</summary>

Compare the formula of `instance_norm` with what `adain` has to do. Which array takes the place of `gamma`, and which the place of `beta`? What is their shape?

</details>

## Theory

### Why two numbers are enough for a look

Take an image and double its contrast, then make it brighter: every number $x$ of a channel becomes $a x + b$ with $a > 0$. The mean becomes $a\mu + b$ and the deviation $a\sigma$, so

$$\frac{(a x + b) - (a \mu + b)}{a \sigma} = \frac{x - \mu}{\sigma}$$

The normalized channel is the same as before. Every change of this kind is gone, and what remains is the pattern. Such a change can be put back with any other $a$ and $b$, and `adain` takes those of the style image.

## Explanation

The two functions share all their code: `adain` is instance normalization whose `gamma` and `beta` are measured and not learned. This is why it helps to allow the shape `(N, C)`, one pair for each image and channel.

This is [group normalization](dl-training-group-norm) with as many groups as channels. Batch normalization would mix the looks of all images in a batch, which is what one does not want here.

In PyTorch, `torch.nn.InstanceNorm2d` has no `gamma` and `beta` unless you ask for them with `affine=True`. StyleGAN began with `adain` as well: there, the two numbers per channel come from a small network and steer the look of a generated face.

## Afterwards

<details>
<summary>What does instance normalization remove from an image, and what does it keep?</summary>

It removes the mean and the spread of every channel, which carry brightness and contrast. The pattern within the channel stays.

</details>

<details>
<summary>How do you give the features of one image the style of another?</summary>

Normalize each channel to mean 0 and deviation 1, then multiply by the deviation of the same channel in the style image and add its mean.

</details>
