---
name: numpy-silent-copies-from-non-contiguous-layouts
title: "Why view() fails, and reshape() copies without a word (strides)"
tags: [numpy, memory, pytorch]
difficulty: Advanced
---

## Statement

"view size is not compatible with input tensor's size and stride. Use .reshape(...) instead." Everybody who works with PyTorch has seen this. One writes `reshape`, the error is gone, and with it the promise that no memory is copied. In NumPy, `reshape` never says that it has copied. If one then writes into the result, the original stays as it was.

Whether a new shape is possible without a copy depends on the [strides](numpy-strides-contiguity): how many bytes one goes on in memory for one step along each axis. An array of 3 rows with 4 numbers of 8 bytes has the strides `(32, 8)`. Its transpose has the shape `(4, 3)` and the strides `(8, 32)`. If one reads it line by line, one jumps back and forth, and no single stride can do that. So it cannot become one flat axis.

Write two functions. Shapes and strides are tuples of whole numbers.

- `collapse(shape, strides)` joins axes that lie one behind the other in memory. First, axes of length 1 are left out. Then two neighbors become one axis if a step along the left one is as long as the whole right one: `strides[i] == shape[i + 1] * strides[i + 1]`. The new axis has the product of the lengths and the stride of the right one. This goes on until no neighbors can be joined. It returns the pair of the shape and the strides that are left.
- `view_strides(shape, strides, new_shape)` returns the strides with which the same memory has the new shape, in the same order of the elements, or `None` if there are none and one has to copy.

### Example

```python
a = np.arange(12.0).reshape(3, 4)
for name, x in (("a", a), ("a.T", a.T), ("a[:, :2]", a[:, :2])):
    print(name, x.shape, x.strides, "->", collapse(x.shape, x.strides))

print(view_strides(a.shape, a.strides, (2, 6)))
print(view_strides(a.T.shape, a.T.strides, (12,)))
print(view_strides(a.T.shape, a.T.strides, (2, 2, 3)))
b = a.T.reshape(12)
b[:] = 0
print(a[0])
```

```text output
a (3, 4) (32, 8) -> ((12,), (8,))
a.T (4, 3) (8, 32) -> ((4, 3), (8, 32))
a[:, :2] (3, 2) (32, 8) -> ((3, 2), (32, 8))
(48, 8)
None
(16, 8, 32)
[0. 1. 2. 3.]
```

### Rules

- All lengths are at least 1, and the new shape has as many elements as the old one.
- Strides can be negative, as in `a[::-1]`.
- If the new shape has axes of length 1, their strides are of no importance, and the tests do not look at them.

### Hints

<details>
<summary>Hint 1: from the right</summary>

Think of the collapsed axes as pieces of tape. Go through the new shape from the right and cut the last piece into axes: the first gets the stride of the tape, the next one the stride times the length of the first, and so on. What must have happened when a piece is used up?

</details>

<details>
<summary>Hint 2: when it cannot work</summary>

An axis must lie on one piece of tape. If the piece has 4 elements left and the next axis needs 6, or if it needs 3, there is no view.

</details>

## Theory

### Pieces of tape

After `collapse`, each axis that is left is a stretch of memory that one can walk along with a fixed step. Between two of them there is a jump. A new shape may cut the stretches into smaller ones, but none of its axes may go across a jump.

So the transposed array can become `(2, 2, 3)`: its first axis, with 4 elements, is cut in two. It cannot become `(6, 2)`, since the axis with 6 elements would have to go across the border.

An array that lies in one piece has a single axis after `collapse`. Every shape is possible for it. That is what `contiguous` means.

### What a copy costs

A copy of a batch of images is a few milliseconds, and nobody notices one. In a loop over a million steps, or with a tensor that fills half of the GPU, it is the difference between working and not working.

## Explanation

The last line of the example is the trap: `b` was filled with zeros, and `a` has not changed. With `a.reshape(12)` in place of `a.T.reshape(12)`, it would have. The same line of code writes into the original in one case and into a copy in the other, and what decides is where the array came from.

This is why PyTorch has two functions. `view` promises that the memory is shared, and fails if it cannot keep the promise. `reshape` promises only the shape. If you write into the result, use `view`. If you only read, use `reshape`.

`x.transpose(1, 2).contiguous().view(...)` is found in nearly every program with attention: after the heads were moved, the last two axes have to be joined, and between them there is a jump. `contiguous()` is the copy, written down where everybody can see it.

## Afterwards

<details>
<summary>What is the difference between view() and reshape() in PyTorch?</summary>

A view always shares the memory, and is an error if this is not possible. Reshape makes a copy in that case and does not say so.

</details>

<details>
<summary>When can two neighboring axes be joined into one without a copy?</summary>

If one step along the left axis is as long as all steps along the right one together. After a transpose this is no longer so.

</details>
