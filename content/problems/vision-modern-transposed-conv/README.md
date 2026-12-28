---
name: vision-modern-transposed-conv
title: Every pixel paints a patch (transposed convolution)
tags: [deep-learning, computer-vision, convolution]
difficulty: Intermediate
---

## Statement

Networks that draw pictures, or color every pixel of one, have to make maps larger again. A *transposed convolution* learns how. An ordinary convolution looks at a patch and writes one number. Here one number paints a patch: the filter, multiplied by the number. Where patches overlap, they are added.

Write two functions:

- `conv_transpose2d(x, kernel, stride=1)` takes a map `x`, $(H, W)$, and a filter, $(k_H, k_W)$. The number $x_{ij}$ paints `x[i, j] * kernel` with the top left corner at row $i s$ and column $j s$. The result is as large as all patches together need:

$$\big((H - 1)\, s + k_H,\;\; (W - 1)\, s + k_W\big)$$

- `coverage(n, k, stride)` says for one axis, with $n$ numbers and a filter of length $k$, how many patches cover each place of the result. It is a list or array of $(n - 1)\, s + k$ whole numbers.

### Example

A map of ones becomes larger with a filter of ones. An even picture should come out.

```python
print(conv_transpose2d(np.ones((3, 3)), np.ones((3, 3)), stride=2).astype(int))
print("filter 3, stride 2:", *coverage(5, 3, 2))
print("filter 4, stride 2:", *coverage(5, 4, 2))
print("filter 2, stride 3:", *coverage(3, 2, 3))
```

```text output
[[1 1 2 1 2 1 1]
 [1 1 2 1 2 1 1]
 [2 2 4 2 4 2 2]
 [1 1 2 1 2 1 1]
 [2 2 4 2 4 2 2]
 [1 1 2 1 2 1 1]
 [1 1 2 1 2 1 1]]
filter 3, stride 2: 1 1 2 1 2 1 2 1 2 1 1
filter 4, stride 2: 1 1 2 2 2 2 2 2 2 2 1 1
filter 2, stride 3: 1 1 0 1 1 0 1 1
```

### Rules

- With a stride larger than the filter, some places are never painted and stay 0.
- The filter is not turned around.
- The result holds floats. Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: paint and add</summary>

Start with zeros in the size of the result. For each $x_{ij}$, *add* to the window that begins at $(i s, j s)$.

</details>

<details>
<summary>Hint 2: coverage is the same thing</summary>

If every number and the whole filter are 1, the result counts the patches.

</details>

## Theory

### Why "transposed"?

A convolution is linear, so it can be written as a matrix $M$ that multiplies all pixels of the picture in one long column. Each row of $M$ belongs to one number of the result and holds the filter at the places of its window. Going back in training multiplies the gradient by $M^T$.

The transposed convolution with the same filter and stride is this multiplication by $M^T$. A row of $M$ gathers from a window. A column of $M^T$ is the same list of weights, and scatters to the window. So for any two maps $u$ and $v$ of fitting sizes

$$\langle \text{conv}(u),\, v \rangle = \langle u,\, \text{transposed}(v) \rangle$$

This is a good test, and it needs no second implementation. The operation is not the inverse, though the name *deconvolution* is still around: it brings back the size, not the picture.

## Explanation

The first output shows a famous flaw. The input is the same everywhere, the filter too, and still a checkerboard comes out. With a filter of 3 and a stride of 2, the places are covered once and twice in turn, and in two dimensions once, twice or four times. Pictures from early generators show this pattern in every even area. The network can learn weights that balance it, and seldom learns them exactly.

There are two remedies. If the stride divides the length of the filter, all places are covered equally often, except near the border: 4 and 2, for example. Or one enlarges the map first by repeating pixels, and then uses an ordinary convolution. Most of today's generators do the second.

With the stride 1, nothing gets much larger, only by $k - 1$. This is the way back of an ordinary convolution without a frame.

## Afterwards

<details>
<summary>Where does the checkerboard in generated pictures come from?</summary>

If the stride does not divide the size of the filter, some places are painted by more patches than their neighbors, in a regular pattern. The sum there is larger.

</details>

<details>
<summary>What does the word "transposed" say?</summary>

As a matrix, the operation is the transpose of the convolution with the same filter and stride. It is also how the gradient goes back through that convolution.

</details>

<details>
<summary>Does a transposed convolution undo a convolution?</summary>

No. It brings back the size of the picture, but not its values.

</details>
