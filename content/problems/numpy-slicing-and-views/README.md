---
name: numpy-slicing-and-views
title: A frame around the picture
tags: [numpy, slicing, images]
difficulty: Beginner
---

## Statement

A slice of an array is no copy but a look at a part of it. If you write into the slice, you write into the array. With four slices you can paint a frame around an image, and with one you can cut the middle out of it.

An image has the shape $(H, W)$ for gray or $(H, W, 3)$ for color.

- `add_frame(image, width, value)` paints a frame of `width` pixels in the color `value` *into the image itself*. It returns nothing.
- `inside(image, width)` returns the part inside of such a frame as a view: writing into it changes the image.

```text
. . . . .        # # # # #
. . . . .        # . . . #
. . . . .   ->   # . . . #      width 1
. . . . .        # # # # #
```

### Example

```python
image = np.arange(20).reshape(4, 5)
add_frame(image, 1, 0)
print(image)
part = inside(image, 1)
part[:] = 7
print(image[1], part.shape)
```

```text output
[[ 0  0  0  0  0]
 [ 0  6  7  8  0]
 [ 0 11 12 13  0]
 [ 0  0  0  0  0]]
[0 7 7 7 0] (2, 3)
```

### Rules

- `width` can be 0. Then nothing is painted, and `inside` returns the whole image.
- If the frame is so wide that nothing is left inside, the whole image is painted, and `inside` returns an array without elements.
- For a color image, `value` can be a number or a color of three numbers.

### Hints

<details>
<summary>Hint 1: the last rows</summary>

`image[-2:]` are the last two rows. What is `image[-0:]`? Python knows no $-0$.

</details>

<details>
<summary>Hint 2: count from the front</summary>

The last `width` rows begin at row `H - width`. This expression is also right for a width of 0. What becomes of it if the width is larger than the image?

</details>

## Theory

### The trap of the minus sign

`a[:-n]` means "all but the last $n$", and it is right for every $n$ except 0. `a[:-0]` is `a[:0]`, which is nothing at all. In the same way, `a[-n:]` gives the last $n$, and for 0 everything. As long as $n$ is a fixed number in the program, this does no harm. As soon as it is a variable, somebody will one day set it to 0.

`a[: len(a) - n]` and `a[len(a) - n :]` are right for 0 as well. For $n$ larger than the length, though, `len(a) - n` falls below 0 and counts from the end again.

### Writing into a slice

`image[:2] = 0` fills two rows. NumPy stretches the value to the shape of the slice: a single number everywhere, a color of three numbers to every pixel, because the last axis fits.

`part = image[:2]` and then `part[:] = 0` do the same. `part = 0` does not: it ties the name `part` to a number and leaves the image alone.

## Explanation

The solution computes the two ends once, from the front, and cuts them off with `max`. After that, every case is the same: no width of 0 and no frame that is too wide needs an `if`.

The two pieces at the left and right cover the corners again. That costs nothing worth mentioning, and the lines read better than four pieces that fit exactly.

`image[top:bottom, left:right]` leaves out the third axis, and NumPy takes all of it. This is why the same line works for gray and for color.

`np.pad` is the counterpart: it makes a *new*, larger image with a frame around the old one, and loses no pixels.

## Afterwards

<details>
<summary>What does `a[:-n]` return for n = 0?</summary>

Nothing. $-0$ is 0, so it is `a[:0]`. `a[: len(a) - n]` is right for every n from 0 to the length.

</details>

<details>
<summary>`part = image[:2]`. What is the difference between `part[:] = 0` and `part = 0`?</summary>

The first writes into the image. The second only gives the name `part` to a number.

</details>
