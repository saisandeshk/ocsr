---
name: vision-conv-single-filter
title: A filter slides over the image
tags: [deep-learning, computer-vision, convolution]
difficulty: Beginner
---

## Statement

Where is an edge in this picture? Look at a small patch of 3 by 3 pixels. If it is dark on the left and bright on the right, there is one. A *filter* asks this in numbers: multiply each pixel of the patch by a weight, minus on the left, plus on the right, and add everything up. The more the patch looks like the filter, the larger the sum. Then move on by one pixel and ask again.

This is a convolution. Write `conv2d_single_filter(image, kernel)`. `image` has the shape $(H, W)$ and `kernel` $(k_H, k_W)$. The filter only stands where it fits completely, so the result has the shape $(H - k_H + 1,\ W - k_W + 1)$:

$$\text{out}_{ij} = \sum_{a, b} \text{image}_{i + a,\, j + b} \cdot \text{kernel}_{ab}$$

### Example

A bright square, and a filter that answers to upright edges: positive where it gets brighter from left to right, negative where it gets darker.

```python
image = np.zeros((5, 7))
image[1:4, 2:5] = 1
edges = np.array([[-1.0, 0.0, 1.0]] * 3)
print(conv2d_single_filter(image, edges))
```

```text output
[[ 2.  2.  0. -2. -2.]
 [ 3.  3.  0. -3. -3.]
 [ 2.  2.  0. -2. -2.]]
```

### Rules

- The filter is used as it stands, not turned around.
- It need not be square, and neither need the image.
- The image can hold whole numbers and the filter fractions. The result must not be rounded.
- Two loops over the places of the filter are fine. Inside, no loop is needed. Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: one place</summary>

The patch at place $(i, j)$ is a slice of the image, `image[i : i + kH, …]`. Its shape is that of the filter. Multiply the two and add up.

</details>

<details>
<summary>Hint 2: how many places?</summary>

In a row of 5 pixels, a filter of the width 3 can begin at 0, 1 and 2. How does this number follow from 5 and 3?

</details>

<details>
<summary>Hint 3: which type has the result?</summary>

If you make the empty result with the type of the image, and the image holds whole numbers, every sum is cut off when you write it in. Which type can hold both?

</details>

## Theory

### Why a small filter everywhere

An edge looks the same in the upper left corner and in the lower right. A linear layer would need its own weights for each place and would have to learn the same thing thousands of times. A filter has nine weights and uses them everywhere. This makes convolutions small, and what they learn in one place they know in all.

It also means: if the image is moved by three pixels, so is the result. This property is called *equivariance*.

### A word about the name

In mathematics, a convolution turns the filter around by half a turn first. What is computed here is called *cross-correlation* there. In deep learning nobody makes this difference: the weights are learned, and a network learns the turned filter as well as the other. PyTorch's `conv2d` does not turn it either. If you take a filter from a book on image processing, or use `scipy.signal.convolve2d`, remember it.

## Explanation

`np.result_type(image, kernel)` is the type that can hold products of both. For an image in `uint8` and a filter in floats it is a float.

A filter whose weights add up to 0, as here, answers 0 on every even surface, however bright it is. One whose weights add up to 1 keeps the brightness: nine times $\frac{1}{9}$ blurs the image.

In Python, two loops over a large image are slow. The [matrix form](vision-conv-im2col) of the same calculation is about a hundred times faster.

## Afterwards

<details>
<summary>An image has 28 by 28 pixels, the filter 5 by 5. How large is the result without a frame around the image?</summary>

24 by 24, since $28 - 5 + 1 = 24$.

</details>

<details>
<summary>Why does a convolution need so few weights?</summary>

The same small filter is used at every place. What it has learned at one place holds for all.

</details>

<details>
<summary>What does a filter answer on an even surface if its weights add up to 0?</summary>

0, no matter how bright the surface is. It only answers to changes.

</details>
