---
name: dl-tensor-indexing-slicing
title: A slice is a window, a mask makes a copy
tags: [deep-learning, tensor-ops]
difficulty: Beginner
---

## Statement

`batch = data[0:32]` copies nothing. The batch is a window onto the memory of `data`, which NumPy calls a view, and code that normalizes the batch in place changes the data set. In the next epoch, the same rows are normalized a second time. Rows chosen by a mask or by a list of indices are a copy, and there the same code is harmless.

Write the three ways to choose rows, and a function that tells a window from a copy.

| Function | What it returns |
| --- | --- |
| `basic_slice(a, start, stop)` | the rows from `start` up to, but without, `stop`, as a window |
| `boolean_mask(a, mask)` | the rows for which `mask` is `True`, as a copy |
| `fancy_index(a, indices)` | the rows with these numbers, in this order, as a copy |
| `is_a_view_of(child, parent)` | `True` when a change in one can show in the other |

### Example

Both selections are written into. Only the window leaves a trace in `data`.

```python
data = np.arange(6)
window = basic_slice(data, 1, 4)
window[0] = 99
chosen = fancy_index(data, np.array([4, 5]))
chosen[0] = 77
print(data)
```

```text output
[ 0 99  2  3  4  5]
```

### Rules

- A row is `a[i]`, whatever shape it has. `mask` has one boolean for each row.
- `indices` may name a row twice, and -1 is the last one.
- `is_a_view_of` returns `True` or `False` for any two arrays. `parent` may itself be a window onto something larger, and two windows onto different parts of the same array share nothing.

### Hints

<details>
<summary>Hint 1: three pairs of brackets</summary>

NumPy decides between window and copy by what stands in the brackets. What do you put there for each of the three?

</details>

<details>
<summary>Hint 2: what `base` tells you</summary>

`x.base` is the array that owns the memory of `x`. Try `y = np.arange(10)[2:]` and look at `y[1:].base`. Is it `y`?

</details>

<details>
<summary>Hint 3: ask about the memory</summary>

The owner says too little: two halves of one array have the same owner, and nothing in common. NumPy has a function that compares the memory of two arrays itself. Its name begins with `shares`.

</details>

## Theory

### Why one can be a window and the other cannot

An array is a place in memory where it begins, a shape, and a step for each axis. Rows 2, 3 and 4 of `a` begin at row 2 and follow each other at equal steps, so a new beginning and a new length describe them completely. No number has to move, however many there are.

Rows 0, 3 and 4 have no common step. No beginning, shape and step describe them, so NumPy has to collect them in new memory. It does so even when the indices happen to be evenly spaced, because it does not look at their values to decide.

## Explanation

The first three functions differ only in what stands in the brackets: a slice, an array of booleans, an array of whole numbers.

`child.base is parent` looks like the answer to the fourth, and it works in the first try. It fails when `parent` is a window itself, because `base` leads to the owner of the memory and skips everything in between. Comparing the owners fails the other way: two halves of one array have the same one. `np.shares_memory` compares the places in memory.

PyTorch does the same: slices are views, and masks and index tensors make copies. There, `.clone()` makes a copy of a window. Assigning is another matter: `a[mask] = 0` writes straight into `a`, since nothing is taken out first.

## Afterwards

<details>
<summary>Which of `a[2:5]`, `a[[2, 3, 4]]` and `a[a > 0]` share memory with `a`?</summary>

Only the slice `a[2:5]`. A list of indices and a mask make copies, also when the rows they choose lie side by side.

</details>

<details>
<summary>What is the difference between `a[mask] = 0` and `b = a[mask]; b[:] = 0`?</summary>

The first writes into `a`. The second makes a copy, fills the copy with zeros, and leaves `a` as it was.

</details>

<details>
<summary>`batch = data[i : i + 32]`, then `batch -= batch.mean(axis=0)`. What happens to `data`?</summary>

It changes, because the batch is a window onto it. `batch = batch - batch.mean(axis=0)` makes a new array and leaves the data alone.

</details>
