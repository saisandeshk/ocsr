---
name: vision-conv-padding
title: A frame of zeros
tags: [deep-learning, computer-vision, convolution]
difficulty: Beginner
---

## Statement

Each [convolution](vision-conv-single-filter) with a filter of 3 by 3 makes the image smaller by one pixel on each side. After ten layers, twenty rows are gone. And a pixel in the corner is seen by a single place of the filter, one in the middle by nine. The remedy for both is a frame of zeros around the image before the filter slides over it.

Write `conv2d_with_padding(image, kernel, padding="valid")`:

- `"valid"`: no frame. The filter only stands where it fits.
- `"same"`: a frame that is wide enough for the result to have the same size as the image.

`image` is $(H, W)$, `kernel` is $(k_H, k_W)$. The starter brings `conv2d_single_filter(image, kernel)` along.

### Example

A blur over a white image. In the middle nothing changes. At the edges, zeros are mixed in, and it gets darker.

```python
white = np.ones((3, 4))
blur = np.full((3, 3), 1 / 9)
print(conv2d_with_padding(white, blur, "same").round(2))
print(conv2d_with_padding(white, blur, "valid"))
```

```text output
[[0.44 0.67 0.67 0.44]
 [0.67 1.   1.   0.67]
 [0.44 0.67 0.67 0.44]]
[[1. 1.]]
```

### Rules

- The two sides of the filter can have different lengths, and then so has the frame.
- For `"same"`, both have to be odd, or the frame could not be equally wide on both sides. Otherwise raise a `ValueError`.
- Any other word for `padding` raises a `ValueError` as well.
- `image` is not changed.

### Hints

<details>
<summary>Hint 1: how wide is the frame?</summary>

Without a frame, $k - 1$ rows are lost. The frame has to bring them back, one half at the top and one at the bottom.

</details>

<details>
<summary>Hint 2: putting it around</summary>

`np.pad(image, ((top, bottom), (left, right)))` puts zeros around an array.

</details>

## Theory

### What the zeros do

The network sees a black border around every picture. This seems strange, and in the example one can see that the result is wrong at the edge. In practice it does no harm, and it has a side effect: the filter can notice where the border is, and so the network learns something about places, which a pure convolution could not. Other ways are to repeat the outermost pixels (`mode="edge"`) or to mirror the image.

### Counting sizes

For a frame of $p$ on each side, the length of the result is $L + 2p - k + 1$. With $p = \frac{k - 1}{2}$ this is $L$. A filter of 3 needs a frame of 1, one of 5 a frame of 2, one of 7 a frame of 3. In network code you often see `kernel_size=3, padding=1`: this is what it means.

## Explanation

The function reduces the new case to the old one: make the image larger, then use the convolution that is there. This cannot get out of step with it.

For a filter with an even length, $k - 1$ is odd, and one side would get one zero more than the other. PyTorch accepts `padding="same"` for it and puts the additional zero at the end, with a warning about the copy. Here it is an error, since odd filters are what nearly everybody uses.

## Afterwards

<details>
<summary>How wide is the frame for a filter of 5 by 5, if the image should keep its size?</summary>

2 pixels on each side, $(5 - 1) / 2$.

</details>

<details>
<summary>What are the two reasons for a frame around the image?</summary>

The image does not shrink with each layer, and the pixels at the edge are seen as often as others, or nearly.

</details>
