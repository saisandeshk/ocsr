---
name: numpy-strides-contiguity
title: Where does element (i, j, k) stand?
tags: [numpy, memory, strides]
difficulty: Intermediate
---

## Statement

Memory is one long line of bytes. An array with three axes has to be put into this line somehow, and the array must know how to find element $(i, j, k)$ again. It keeps one number for each axis, the *stride*: how many bytes to go for one step along this axis. Then the place is a sum:

$$\text{offset}(i, j, k) = i \cdot s_0 + j \cdot s_1 + k \cdot s_2$$

In the usual order, called C, the last axis runs fastest: neighbors in a row are neighbors in memory. In Fortran order, the first one does.

```text
shape (2, 3), 8 bytes each

C order         a00 a01 a02 a10 a11 a12      strides (24, 8)
Fortran order   a00 a10 a01 a11 a02 a12      strides (8, 16)
```

Write three functions.

- `strides_for(shape, itemsize, order="C")` returns the strides of a new array as a tuple. `order` is `"C"` or `"F"`.
- `offset_of(index, strides)` returns how many bytes from the start an element stands.
- `is_contiguous(shape, strides, itemsize)` says whether the elements lie side by side in C order, without a gap.

### Example

```python
print(strides_for((2, 3), 8), strides_for((2, 3), 8, "F"))
print(offset_of((1, 2), (24, 8)), offset_of((1, 2), (8, 16)))
a = np.zeros((4, 6))
for part in (a, a[:, ::2], a[1:3], a.T):
    print(part.strides, is_contiguous(part.shape, part.strides, 8))
```

```text output
(24, 8) (8, 16)
40 40
(48, 8) True
(48, 16) False
(48, 8) True
(8, 48) False
```

### Rules

- Work from the numbers only: these functions get no array.
- An axis of length 1 is never stepped along, so its stride does not matter for `is_contiguous`. An array without any elements counts as contiguous.
- A shape can be empty, `()`, for a single number.

### Hints

<details>
<summary>Hint 1: from the fast end</summary>

In C order, the last axis has the stride `itemsize`. How far is one step along the axis before it? It has to pass over everything behind it.

</details>

<details>
<summary>Hint 2: the other order is the same turned around</summary>

If you have the strides for C order, what do you get for the shape read backwards?

</details>

<details>
<summary>Hint 3: when is there no gap?</summary>

Go through the axes from the last to the first, and carry along what the stride should be. Which axes do you pass over?

</details>

## Theory

### Why it matters for speed

The processor fetches memory in pieces of 64 bytes, eight numbers at a time. If you walk along the axis with the small stride, seven of eight numbers are there already. Along the other axis, each step fetches a new piece and uses one number of it. The sum over the columns of a large matrix and the sum over its rows need the same additions, and can differ in time by a factor of five.

### What changes only the strides

Transposing swaps the strides and moves nothing. `a[:, ::2]` doubles one. `a[::-1]` makes one negative and starts at the end. All of these take the same time for ten numbers and for ten billion, and all of them give views.

An array that is not contiguous can be used like any other. But some functions need the plain order, such as those that hand the memory to a C library or to a GPU. They make a copy first, `np.ascontiguousarray`, or stop with a message. In PyTorch, `x.view(...)` after `x.transpose(...)` fails for this reason, and `x.contiguous()` helps.

## Explanation

Both loops run from the last axis to the first and carry a product along: the size of everything behind this axis.

For Fortran order, the function calls itself with the shape turned around and turns the result around. This is shorter than a second loop and cannot get out of step with the first.

The rule for axes of length 1 is the one NumPy uses. `np.zeros((1, 5))[:, :]` can have any number as its first stride, and it is still contiguous. Without this rule, an array with one row would be copied for nothing.

`a.strides` and `a.flags` show all of this for a real array.

## Afterwards

<details>
<summary>What is a stride?</summary>

The number of bytes from one element to the next along an axis.

</details>

<details>
<summary>An array has the shape (4, 5, 6) with 8 bytes each in C order. What are its strides?</summary>

(240, 48, 8): the last axis one element, the one before it a row of 6, and the first a table of 30.

</details>

<details>
<summary>What does transposing an array do to its memory?</summary>

Nothing. It swaps the strides and the lengths, and the result is a view.

</details>
