---
name: numpy-assemble-prepare-batch
title: From pictures to a batch (transpose, not reshape)
tags: [numpy, axes, images]
difficulty: Intermediate
---

## Statement

A picture from a file has the shape $(H, W, 3)$: for each pixel its red, green and blue, as whole numbers from 0 to 255. A network wants a *batch* with the shape $(N, 3, H, W)$: several pictures at once, and for each one three whole planes, first the red one. The numbers should be small, with a mean near 0 and a spread near 1 in every color.

`reshape` gives this shape at once, and what comes out is noise. It keeps all numbers in their old row and only draws other borders. So red, green and blue of the first pixels end up as neighbors in the same plane. No error appears, and the network learns badly.

Write two functions. `mean` and `std` have the shape $(3,)$, one number for each color.

- `to_batch(images, mean, std)` takes a list of $N$ pictures $(H, W, 3)$ of type `uint8`. It divides the numbers by 255, subtracts the mean of the color and divides by its spread. It returns a `float32` array $(N, 3, H, W)$.
- `to_images(batch, mean, std)` goes back, so that one can look at what the network sees. It returns a `uint8` array $(N, H, W, 3)$.

### Example

The first picture is red on the left and blue on the right.

```python
red, blue = [255, 0, 0], [0, 0, 255]
picture = np.array([[red, red, blue], [red, red, blue]], dtype=np.uint8)
mean, std = np.zeros(3), np.ones(3)
batch = to_batch([picture, 255 - picture], mean, std)
print(batch.shape, batch.dtype)
print(batch[0, 0], "the red plane")
print(picture.reshape(3, 2, 3)[0] / 255, "with reshape")
print(np.array_equal(to_images(batch, mean, std)[1], 255 - picture))
```

```text output
(2, 3, 2, 3) float32
[[1. 1. 0.]
 [1. 1. 0.]] the red plane
[[1. 0. 0.]
 [1. 0. 0.]] with reshape
True
```

### Rules

- A single picture gives a batch of one: $(1, 3, H, W)$.
- On the way back, round to the nearest whole number. What lies below 0 or above 255 becomes 0 or 255.
- `to_images(to_batch(images, …), …)` is exactly what went in.
- If the pictures have different sizes, raise a `ValueError`. Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: a new axis for the pictures</summary>

`np.concatenate` puts arrays together along an axis that they have already. Ten pictures would become one very tall picture. Which function makes a new axis?

</details>

<details>
<summary>Hint 2: when to calculate, when to turn</summary>

`mean` has the shape $(3,)$, and broadcasting lines shapes up at the right end. In which of the two orders of the axes does it fit without any help?

</details>

<details>
<summary>Hint 3: the way back into a byte</summary>

`astype(np.uint8)` cuts off what follows the point: 254.99998 becomes 254. And 256 becomes 0.

</details>

## Theory

### Two operations that give the same shape

Take a picture of $2 \times 2$ pixels, with the numbers in the order in which they lie in memory:

```text
r0 g0 b0   r1 g1 b1   r2 g2 b2   r3 g3 b3

reshape(3, 2, 2)[0]          transpose(2, 0, 1)[0]
r0 g0                        r0 r1
b0 r1                        r2 r3
```

`reshape` never changes which number follows which. It only counts them off anew. `transpose` changes the order of the axes: the element at $(h, w, c)$ is found at $(c, h, w)$ afterwards. If axes have to trade places, it is always `transpose`, `moveaxis` or `swapaxes`. `reshape` is for splitting an axis in two and for joining two neighbors into one.

A shape cannot tell the difference. So try such code with a picture whose colors you can check by eye, and with a height that differs from the width.

## Explanation

The calculation comes before the transpose, because there the colors stand on the last axis, and a mean with the shape $(3,)$ lines up with it. After it, one would have to write `mean[:, None, None]`. A picture of 3 pixels in width would accept the wrong version without an error.

`np.stack` raises a `ValueError` for pictures of different sizes by itself. In practice one scales them or cuts a piece out of the middle first.

`transpose` copies nothing: it returns a view with other strides. The numbers lie in memory as before, and a network that walks through a plane has to jump. That is why one often finds `np.ascontiguousarray` behind it.

PyTorch expects $(N, C, H, W)$. TensorFlow, Matplotlib, Pillow and OpenCV expect the color at the end, and OpenCV gives it in the order blue, green, red. If a picture looks as if it was taken under water, that is the reason.

If a single picture is to go through a network, it needs an axis for the batch as well: `x[None]`. On the way out, take it off with `x[0]` or `squeeze(0)`. A `squeeze()` without a number removes *every* axis of length 1, and with a batch of one that hits the wrong ones too.

## Afterwards

<details>
<summary>When do you need <code>transpose</code>, and when <code>reshape</code>?</summary>

`transpose` if axes trade places. `reshape` if an axis is split or neighbors are joined, with the order of the numbers in memory unchanged. Both can give the same shape, and only one is right.

</details>

<details>
<summary>What is the difference between <code>np.stack</code> and <code>np.concatenate</code>?</summary>

`stack` makes a new axis: ten arrays $(H, W)$ become $(10, H, W)$. `concatenate` puts them together along an axis that exists: $(10 H, W)$.

</details>

<details>
<summary>What can go wrong with <code>x.astype(np.uint8)</code>?</summary>

It cuts off what follows the point, and numbers outside of 0 to 255 start over at the other end. So first round, then limit, then change the type.

</details>
