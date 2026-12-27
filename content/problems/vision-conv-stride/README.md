---
name: vision-conv-stride
title: Take larger steps
tags: [deep-learning, computer-vision, convolution]
difficulty: Beginner
---

## Statement

If the filter moves on by two pixels in place of one, the result has half the height and half the width. Networks use this to go from many small details to a few large things: from edges to eyes, and from eyes to faces.

Write `conv2d_with_stride(image, kernel, stride=1)`. The filter stands at the rows $0, s, 2s, \dots$ and at the columns $0, s, 2s, \dots$, as long as it fits completely. The result has the shape

$$\left( \left\lfloor \frac{H - k_H}{s} \right\rfloor + 1,\ \left\lfloor \frac{W - k_W}{s} \right\rfloor + 1 \right)$$

### Example

A filter of 2 by 2 with steps of 2 cuts the image into tiles. In the second image, the last column is never seen.

```python
mean = np.full((2, 2), 0.25)
print(conv2d_with_stride(np.arange(16.0).reshape(4, 4), mean, stride=2))
print(conv2d_with_stride(np.arange(20.0).reshape(4, 5), mean, stride=2))
```

```text output
[[ 2.5  4.5]
 [10.5 12.5]]
[[ 3.  5.]
 [13. 15.]]
```

### Rules

- Compute only the places that are needed, not all places with a slice at the end.
- What is left over at the right and at the bottom is not used.
- The image can hold whole numbers and the filter fractions. The result must not be rounded.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: two kinds of coordinates</summary>

Place $(i, j)$ of the result belongs to the patch that begins at $(i \cdot s, j \cdot s)$ in the image. Keep the two apart, with a name for each.

</details>

<details>
<summary>Hint 2: how many fit?</summary>

The last filter may begin at $H - k_H$ at the latest. How many multiples of $s$ are there from 0 up to that?

</details>

## Theory

### What a layer can see

One number behind a filter of 3 by 3 knows 3 by 3 pixels. A second such layer on top: 5 by 5. A third one: 7 by 7. This grows slowly. If the first layer takes steps of 2, a step in the second layer is two pixels wide, and the same three layers see 11 by 11. This is called the *receptive field*. Without larger steps, a network would need dozens of layers until it sees a whole face.

It also saves work. Half the height and half the width are a quarter of the places, and all layers behind have a quarter to do.

### What is lost

With a step of 2, the result depends on whether an edge lies on an even or an odd pixel. Move the image by one, and the numbers change a lot. The convolution is no longer quite the same everywhere. One can blur a little before the step, which is what one does with sound as well.

## Explanation

Computing everything and taking every second place, `full[::2, ::2]`, gives the same numbers and does four times the work.

The rounding down in the formula is what happens at the right edge: 5 columns with a filter of 2 and steps of 2 give $\lfloor 3 / 2 \rfloor + 1 = 2$ places, and the fifth column is not seen. If an image has to keep all of its columns, choose a frame or a size that comes out even.

If the step is as large as the filter, the patches do not overlap. This is how a vision transformer cuts its [tiles](numpy-reshaping): `nn.Conv2d(3, 768, kernel_size=16, stride=16)`.

## Afterwards

<details>
<summary>An image of 32 by 32, a filter of 3 by 3, steps of 2, no frame. How large is the result?</summary>

15 by 15: $\lfloor 29 / 2 \rfloor + 1$.

</details>

<details>
<summary>Why do networks take larger steps in some layers?</summary>

The layers behind see a larger part of the image, and they have fewer places to compute.

</details>
