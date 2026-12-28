---
name: vision-gaussian-blur
title: A blur in two cheap passes (Gaussian blur)
tags: [computer-vision, image-processing, convolution, efficiency]
difficulty: Beginner
---

## Statement

A blur replaces each pixel by a mean of its surroundings. If near pixels count more than far ones, with the weights of a bell curve, the result is soft and has no strange patterns. It takes away noise, and it is the first step before a picture is made smaller. And it has a property that makes it fast: one can blur all rows first, and then all columns.

Write two functions:

- `gaussian_kernel(size, sigma)` returns `size` weights, $(\text{size},)$. `size` is odd, $r = (\text{size} - 1) / 2$, and for $k = 0, \dots, \text{size} - 1$

$$w_k = \frac{1}{Z} \exp\!\left(-\frac{(k - r)^2}{2 \sigma^2}\right)$$

  where $Z$ is chosen so that the weights add up to 1.
- `gaussian_blur(img, size, sigma)` blurs a picture, $(H, W)$, along the rows and then along the columns with these weights. The size stays the same. Outside of the picture, the nearest pixel at the border is repeated.

### Example

One bright pixel becomes a round spot. Then a picture with noise.

```python
print(gaussian_kernel(5, 1.0).round(3))
spot = np.zeros((7, 7))
spot[3, 3] = 1000
print(gaussian_blur(spot, 5, 1.0).round().astype(int))
noise = np.random.default_rng(0).normal(size=(200, 200))
print("spread of the noise:", noise.std().round(2),
      "and after the blur:", gaussian_blur(noise, 13, 2.0).std().round(2))
```

```text output
[0.054 0.244 0.403 0.244 0.054]
[[  0   0   0   0   0   0   0]
 [  0   3  13  22  13   3   0]
 [  0  13  60  98  60  13   0]
 [  0  22  98 162  98  22   0]
 [  0  13  60  98  60  13   0]
 [  0   3  13  22  13   3   0]
 [  0   0   0   0   0   0   0]]
spread of the noise: 1.0 and after the blur: 0.15
```

### Rules

- `size` can be larger than the picture.
- `img` can hold whole numbers. The result holds floats, and `img` is not changed.
- A picture of 1,000 by 1,000 pixels with 31 weights takes less than a second.

### Hints

<details>
<summary>Hint 1: a loop over the weights, not over the pixels</summary>

After padding, the whole picture moved by $k$ columns is a slice, `padded[:, k : k + W]`. Multiply it with weight $k$ and add up.

</details>

<details>
<summary>Hint 2: the border</summary>

`np.pad(img, ((0, 0), (r, r)), mode="edge")` repeats the first and the last column $r$ times.

</details>

<details>
<summary>Hint 3: write it once</summary>

Blurring the columns is blurring the rows of the transposed picture.

</details>

## Theory

### Why two passes are enough

The weight of a pixel that is $a$ rows and $b$ columns away should fall with the distance, which is $a^2 + b^2$ when squared:

$$e^{-\frac{a^2 + b^2}{2\sigma^2}} = e^{-\frac{a^2}{2\sigma^2}} \cdot e^{-\frac{b^2}{2\sigma^2}}$$

So the table of weights is a product of a column and a row. Then the sum over the window can be split, first over $b$ and then over $a$:

$$\sum_a \sum_b w_a w_b\, x_{i+a,\, j+b} = \sum_a w_a \Big( \sum_b w_b\, x_{i+a,\, j+b} \Big)$$

The bracket is the picture with blurred rows. For a window of $k$ by $k$, each pixel needs $2k$ multiplications in place of $k^2$: 62 in place of 961 for $k = 31$. No other round window has this property.

## Explanation

The window has to be large enough for the bell curve. At a distance of $3\sigma$, a weight is only 1% of the middle one, so `size` $\approx 6\sigma + 1$ is a common choice. With a window that is too small, the bell is cut off and the blur is weaker than $\sigma$ says.

If one blurs twice, with $\sigma_1$ and then $\sigma_2$, it is the same as one blur with $\sqrt{\sigma_1^2 + \sigma_2^2}$, apart from the border, for the same reason that the variances of independent numbers add up. So a strong blur can be made of weak ones, and blurring four times doubles $\sigma$.

What does a blur cost the picture? It takes away all that is finer than about $\sigma$, noise and details alike. It cannot know which is which. Edges become ramps. Methods such as [total variation](vision-total-variation) treat edges with more care and cost much more. The difference between a picture and its blurred version is also of use. It holds the fine details, and adding it once more makes a picture look sharper.

## Afterwards

<details>
<summary>How many multiplications for each pixel does a window of 21 by 21 need in two passes?</summary>

$2 \cdot 21 = 42$, in place of 441.

</details>

<details>
<summary>Why must the weights add up to 1?</summary>

Otherwise the picture gets darker or brighter. With the sum 1, an even area keeps its value.

</details>

<details>
<summary>A picture is blurred twice with sigma 3. Which single blur does the same?</summary>

One with $\sigma = \sqrt{3^2 + 3^2} \approx 4.24$.

</details>
