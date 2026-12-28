---
name: vision-conv-im2col
title: A convolution is a matrix product
tags: [deep-learning, computer-vision, convolution, performance]
difficulty: Intermediate
---

## Statement

At each place, a filter multiplies a patch of the image with its weights and adds everything up. That is a dot product of two long vectors. And many dot products of many vectors with many others are one matrix product, for which there are libraries that have been tuned for forty years.

So: lay out each patch as a *row* of a matrix, and each filter as a *column* of another. One product computes every filter at every place.

```text
patches                          filters
(places, C_in*kH*kW)      @      (C_in*kH*kW, C_out)      =     (places, C_out)

[ patch at (0,0) as a row ]      [ f  f         ]
[ patch at (0,1)          ]      [ 0  1   ...   ]
[ ...                     ]      [ |  |         ]
```

This is called *im2col*. Write `conv2d_im2col(image, kernel)` with the same contract as the [slow version](vision-conv-multi-filter): `image` $(C_\text{in}, H, W)$, `kernel` $(C_\text{out}, C_\text{in}, k_H, k_W)$, result $(C_\text{out},\ H - k_H + 1,\ W - k_W + 1)$. This time without any loop in Python.

`np.lib.stride_tricks.sliding_window_view(image, (kH, kW), axis=(1, 2))` returns all patches as a view with the shape $(C_\text{in}, \text{rows}, \text{columns}, k_H, k_W)$.

### Example

```python
rng = np.random.default_rng(0)
image, kernel = rng.normal(size=(3, 64, 64)), rng.normal(size=(16, 3, 3, 3))
maps = conv2d_im2col(image, kernel)
print(maps.shape)
print(np.isclose(maps[5, 10, 20], np.sum(image[:, 10:13, 20:23] * kernel[5])))
```

```text output
(16, 62, 62)
True
```

### Rules

- An image of 3 by 224 by 224 with 64 filters of 3 by 3 takes less than two seconds. With loops it takes about a minute.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: a patch in one row</summary>

The three axes that belong to a patch, $C_\text{in}$, $k_H$ and $k_W$, have to stand side by side at the end before a reshape can join them. Where do they stand in the view?

</details>

<details>
<summary>Hint 2: a filter in one column</summary>

The weights of a filter have to be laid out in the same order as the pixels of a patch. `kernel.reshape(C_out, -1)` does this. Which way round must it be for the product?

</details>

<details>
<summary>Hint 3: back into maps</summary>

The product has a row for each place and a column for each filter. The result wants the filters in front, and the places as rows and columns again.

</details>

## Theory

### Why it is faster, although it does more

The matrix of patches holds each pixel $k_H \cdot k_W$ times, so for a filter of 3 by 3 it needs nine times the memory of the image. The number of multiplications is the same as with the loops. But a matrix product reads the memory in order, uses all cores, and multiplies eight or sixteen numbers at once. It gets close to what the processor can do at all. A loop in Python spends nearly all of its time asking what to do next.

### The same trick elsewhere

The backward step of a convolution is also a matrix product, with the same patches turned over. Libraries for GPUs use this form or a relative of it. For filters of 3 by 3, there is a cleverer method named after Winograd, which needs fewer multiplications.

## Explanation

The steps are always the same: a view of all patches, `transpose` to bring together what belongs together, `reshape` to make a matrix. The reshape copies here, because the axes do not lie one behind the other in memory. This copy is the price.

The result has the filters in the last axis. `.T` puts them in front, and then the reshape makes maps of the rows. The other order, first the reshape and then a transpose, works as well.

`np.einsum("chwij,fcij->fhw", windows, kernel)` says the same in one line and is slower for large sizes, since it does not always find the way to a matrix product.

## Afterwards

<details>
<summary>How does a convolution become a matrix product?</summary>

Each patch is laid out as a row, each filter as a column. Every entry of the product is one filter at one place.

</details>

<details>
<summary>What does im2col cost, and why does it pay?</summary>

Memory: every pixel stands in as many rows as there are patches that contain it. It pays because matrix products run close to the limit of the processor.

</details>
