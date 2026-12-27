---
name: dl-tensor-reshape-transpose
title: Reshape keeps the order, transpose changes it
tags: [deep-learning, tensor-ops]
difficulty: Intermediate
---

## Statement

In memory, an array is one long line of numbers. The shape says how to walk through it: in an array of shape `(2, 3, 4)`, one step along the last axis goes 1 number further, one along the middle axis 4 numbers, and one along the first axis 12. So the element `[i, j, k]` is number `12 * i + 4 * j + k` of the line.

Attention splits its heads with a reshape and a transpose, one after the other. Whoever mixes them up gets the right shape with the wrong numbers.

| Function | What it returns |
| --- | --- |
| `reshape(a, shape)` | the same line of numbers in another shape |
| `permute(a, dims)` | the axes in another order: axis `d` of the result is axis `dims[d]` of `a` |
| `transpose(a, dim0, dim1)` | these two axes exchanged, all others where they were |

Find the elements for `permute` by counting steps, as above.

### Example

Both results have the shape `(3, 2)`. Only the second one turns rows into columns.

```python
a = np.arange(6).reshape(2, 3)
print(reshape(a, (3, 2)))
print(transpose(a, 0, 1))
```

```text output
[[0 1]
 [2 3]
 [4 5]]
[[0 3]
 [1 4]
 [2 5]]
```

### Rules

- `reshape` may use NumPy's. One length may be `-1`: it follows from the others.
- The other two do without NumPy's own: `np.transpose`, `np.swapaxes`, `np.moveaxis`, `np.einsum`, `.T` and their relatives.
- `dims` names every axis of `a` once. Axes may be counted from the end: `transpose(a, -2, -1)` exchanges the last two.
- `a` stays as it was, and may itself be a slice or the transpose of another array.

### Hints

<details>
<summary>Hint 1: the steps</summary>

For the shape `(2, 3, 4)` the steps are 12, 4 and 1. How does each follow from the lengths behind it?

</details>

<details>
<summary>Hint 2: what an axis takes along</summary>

When an axis moves to another place, its length and its step move with it. For `dims = (2, 0, 1)` the lengths become `(4, 2, 3)` and the steps `(1, 12, 4)`. So where in the line is the element `[x, y, z]` of the result?

</details>

<details>
<summary>Hint 3: all positions at once</summary>

Build an array that holds, for each element of the result, its number in the line. Begin with a single 0. For each axis of the result, add a new last axis and `np.arange(length) * step`. Then `a.reshape(-1)` is the line, and it can be indexed with the whole array.

</details>

## Explanation

`steps[d]` is the product of all lengths behind axis `d`. The array of positions grows by one axis in each round of the loop, and broadcasting adds the steps of the new axis to everything that is there already. `transpose` is the permutation in which two entries have changed places.

`a.reshape(-1)` reads the elements in the order of their indices, whatever `a` looks like in memory. That is why a slice or a transposed array works as well.

NumPy and PyTorch do not move a single number for a transpose. They return a new view on the same memory, with the lengths and the steps (`strides`) in another order. Such a view is no longer one line, which is why `.view()` refuses it in PyTorch after a `.transpose()`, until `.contiguous()` has made a copy.

## Afterwards

<details>
<summary>`x` has the shape `(batch, seq, heads, d)`. Why is `x.reshape(batch, heads, seq, d)` wrong when you want the heads in front?</summary>

The reshape keeps the order of the numbers and only counts them off differently, so numbers of different tokens end up in one head. The axes have to change places: `x.transpose(1, 2)`.

</details>

<details>
<summary>Why does a transpose cost nothing in PyTorch, even for a large tensor?</summary>

No number is moved. The result shares the memory of the original, and only the lengths and strides of its axes stand in another order.

</details>

<details>
<summary>In an array of shape `(2, 3, 4)`, how far apart in memory are `[0, 0, 0]` and `[1, 0, 0]`?</summary>

12 numbers, the product of the lengths behind the first axis: `3 * 4`.

</details>
