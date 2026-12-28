---
name: mlc-view-shape-strides
title: Windows that copy nothing
tags: [numpy, memory, strides, convolution]
difficulty: Intermediate
---

## Statement

A convolution looks at small windows of an image, one beside the other, and neighbors overlap. If you copied each window, an image with a million pixels and windows of 3 by 3 would become nine million numbers. It is not necessary. All windows can be *one array* on the same memory: only the strides have to be right.

```text
x                    0  1  2  3  4  5  6          stride 1
windows of 3,        [0  1  2]                    row 0 begins at 0
every 2nd place            [2  3  4]              row 1 begins at 2
                                 [4  5  6]        row 2 begins at 4
```

Along a row, one goes one element on. From one row to the next, two. Both are fixed distances, and more than that a view does not need.

Write two functions.

`windows(x, size, step=1)` takes an array $(N,)$ and returns a view of the shape $(W, \text{size})$: row $w$ is the window that begins at $w \cdot \text{step}$. There are as many rows as fit completely.

`windows_2d(image, size, step=1)` takes an image $(H, W)$ and returns a view of the shape $(R, C, \text{size}, \text{size})$, where entry $[r, c]$ is the window with its upper left corner at $(r \cdot \text{step}, c \cdot \text{step})$.

Use `np.lib.stride_tricks.as_strided(x, shape, strides)`. It makes a view with any shape and any strides, and checks nothing.

### Example

```python
x = np.arange(7)
print(windows(x, 3, step=2))
print(np.shares_memory(x, windows(x, 3)))

image = np.arange(16).reshape(4, 4)
print(windows_2d(image, 2, step=2)[1, 0])
kernel = np.array([[1, 0], [0, -1]])
print((windows_2d(image, 2) * kernel).sum(axis=(2, 3)))
```

```text output
[[0 1 2]
 [2 3 4]
 [4 5 6]]
True
[[ 8  9]
 [12 13]]
[[-5 -5 -5]
 [-5 -5 -5]
 [-5 -5 -5]]
```

### Rules

- The number of windows is $\lfloor (N - \text{size}) / \text{step} \rfloor + 1$. A wrong number here does not give an error but reads memory that does not belong to the array.
- `x` can itself be a view, such as every second element of an array. Take its strides as they are.
- If `size` is larger than the array, raise a `ValueError`.

### Hints

<details>
<summary>Hint 1: bytes, not elements</summary>

Strides are counted in bytes. `x.strides` has the ones of `x`. If `x` moves on by `s` bytes for each element, how many are they from one window to the next?

</details>

<details>
<summary>Hint 2: two dimensions are twice the same</summary>

Along the rows and the columns of the image, the same thought holds independently. Which four strides belong to the four axes of the result?

</details>

## Theory

### A place that stands in several windows

Element 2 of `x` is in window 0 and in window 1. In memory it exists once. Two different indexes, $(0, 2)$ and $(1, 0)$, lead to the same byte:

$$w \cdot \text{step} \cdot s + i \cdot s$$

This is allowed, and for reading it is what one wants. For writing it is dangerous: `windows(x, 3) += 1` would add to some elements three times. This is why `np.lib.stride_tricks.sliding_window_view` returns a view that cannot be written to.

### From windows to a matrix product

If you lay out each window as a row and the kernel as a column, the convolution is a matrix product, for which there are very fast libraries. This is called *im2col*. The view gives the windows for free. Only laying them out side by side, for the product, takes a copy.

## Explanation

`as_strided` believes everything. With one row too many, the last window reads what happens to stand behind the array, and the result is wrong without a message, or the program crashes. The formula for the number of windows is what makes the function safe.

The strides come from `x.strides`, and not from `x.itemsize`. For `x = a[::2]` the elements are 16 bytes apart, and with `itemsize` the windows would show elements that `x` does not have.

In your own programs, use `sliding_window_view(x, 3)[::2]`, which does the same with all checks.

## Afterwards

<details>
<summary>How many windows of length 5 with a step of 2 fit into 12 elements?</summary>

$\lfloor (12 - 5) / 2 \rfloor + 1 = 4$, beginning at 0, 2, 4 and 6.

</details>

<details>
<summary>Why should you not write into an array of overlapping windows?</summary>

One element stands in several windows but only once in memory. A change in one window changes the others, and adding to all of them counts it several times.

</details>
