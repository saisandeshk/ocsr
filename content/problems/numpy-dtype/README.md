---
name: numpy-dtype
title: Where 200 + 100 is 44 (uint8)
tags: [numpy, dtype, images]
difficulty: Beginner
---

## Statement

The pixels of an image are stored as `uint8`: one byte for each number, from 0 to 255. That saves memory, and it has a catch. An array keeps its type when you calculate with it, and whatever does not fit into the byte starts over at 0. There is no error and no warning. The bright sky in a picture turns black.

```text
200 + 100 = 300     300 - 256 = 44
 10 -  30 = -20     -20 + 256 = 236
```

Write two functions for images of any shape that stay right:

- `brighten(image, amount)` adds `amount`, an integer from -255 to 255, to every pixel. What would be above 255 becomes 255, and what would be below 0 becomes 0.
- `difference(a, b)` returns for each pixel how far the two images lie apart, $|a - b|$. The images have the same shape.

### Example

The first output shows what goes wrong: the two brightest pixels become dark.

```python
image = np.array([[0, 100, 200], [250, 30, 128]], np.uint8)
print(image + 100)
print(brighten(image, 100))
print(brighten(image, -100))
a, b = np.array([10, 200], np.uint8), np.array([30, 50], np.uint8)
print(a - b, difference(a, b))
```

```text output
[[100 200  44]
 [ 94 130 228]]
[[100 200 255]
 [255 130 228]]
[[  0   0 100]
 [150   0  28]]
[236 150] [ 20 150]
```

### Rules

- Images come in as `uint8` and go out as `uint8`.
- The images that are passed in stay as they were.
- No loops.

### Hints

<details>
<summary>Hint 1: when is it too late</summary>

If you clip the sum to 0 to 255 after adding, what do you clip? Which numbers can 200 + 100 still have become?

</details>

<details>
<summary>Hint 2: more room for a moment</summary>

What are the smallest and the largest numbers that can come up on the way? Which type holds them all, also the negative ones?

</details>

## Explanation

The order matters: first a wider type, then the calculation, then the limits, and at the end back to `uint8`. If you clip after a sum of bytes, the 44 is already there, and it looks like any other 44. `int16` holds everything from -32,768 to 32,767, which is plenty, and takes a quarter of the memory of `int64`.

In `difference`, it is enough to widen one side. When two types meet, numpy takes one that can hold both. But `np.abs(a - b)` is of no help, since a byte without a sign is never negative.

Going back is a conversion and not a check. `astype(np.uint8)` cuts 300 down to 44 again, without a word. It is right here because everything was brought between 0 and 255 before.

Newer versions of numpy at least refuse numbers that do not fit at all: `image + 300` and `image + (-50)` raise an `OverflowError`. `image + 100` does not, because 100 is a fine byte. Older versions silently chose a wider type in the first two cases, so the same line can behave in different ways on two computers.

Bytes are for storing. For calculating, images are converted to `float32` right after loading, mostly divided by 255. The other place where you meet this is [counting](problem-106-support-counting): a sum of `int8` products wraps around as well.

## Afterwards

<details>
<summary>What is 200 + 100 in an array of uint8?</summary>

It is 44. The type holds 0 to 255, and what goes beyond starts over at 0. Numpy does not warn for arrays.

</details>

<details>
<summary>How do you add to the pixels of an image without wrapping around?</summary>

Convert to a wider type first, then add, clip to 0 to 255, and convert back.

</details>
