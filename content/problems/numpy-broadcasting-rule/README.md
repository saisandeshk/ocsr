---
name: numpy-broadcasting-rule
title: Stretching is a stride of 0
tags: [numpy, broadcasting, memory, strides]
difficulty: Intermediate
---

## Statement

`table - means` works although `table` has a million rows and `means` only one. It is often said that NumPy *copies* the row a million times. It does nothing of the kind. It reads the same row a million times, and for that it only has to stay in the same place when it goes on to the next row: a step of 0 bytes.

Write `stretch(a, shape)`. It returns a *view* of `a` with the given shape, as broadcasting sees it:

1. Line up both shapes at the right end. `shape` may have more axes on the left.
2. An axis that has the right length already stays as it is.
3. An axis of length 1 is stretched: the new length, and a stride of 0.
4. A new axis on the left also gets a stride of 0.
5. Any other length does not fit: raise a `ValueError`.

Use `np.lib.stride_tricks.as_strided(a, shape, strides)`, which makes a view with any strides. `np.broadcast_to` and arithmetic on the arrays are not allowed.

### Example

```python
row = np.array([1.0, 2.0, 3.0])
wide = stretch(row, (1_000_000, 3))
print(wide[999_999], wide.strides, wide.nbytes, row.nbytes)

column = np.array([[10], [20]])
print(stretch(column, (2, 4)))
```

```text output
[1. 2. 3.] (0, 8) 24000000 24
[[10 10 10 10]
 [20 20 20 20]]
```

### Rules

- Nothing is copied, however large the shape is.
- `shape` with fewer axes than `a` does not fit.
- An axis of length 1 can also be stretched to the length 0.

### Hints

<details>
<summary>Hint 1: from the right</summary>

How many axes come new on the left? For each of the others, compare the old length with the wanted one.

</details>

<details>
<summary>Hint 2: what each axis gets</summary>

The new shape is the one that was asked for. What you have to work out is one stride for each axis. For a new axis it is 0. For the others it is either the old one or 0.

</details>

## Theory

### What a stride of 0 does

Element $(i, j)$ stands at $i \cdot s_0 + j \cdot s_1$. With $s_0 = 0$, the first part disappears, and all rows lead to the same bytes. The array claims to have 24 million bytes, and 24 exist.

NumPy does this inside of every operation with arrays of different shapes. Both are stretched to the common shape, and then one loop runs over both and knows nothing about it.

### Why only an axis of length 1

If two rows were to become four, it would not be clear how: A A B B, or A B A B? NumPy does not guess. With a single row there is only one possibility.

Because the shapes are lined up at the *right*, a vector $(3,)$ always counts as a row. For a column one has to say so, `v[:, None]`. If the rule were the other way round, the mean of each column could not be subtracted as naturally as it is.

## Explanation

`zip(a.shape, a.strides, shape[new:])` walks through the old axes and what is wanted for them. The strides of the new axes are put in front.

The view must not be written to. An element stands in a million places, and `wide += 1` would add a million to it, or something in between, depending on the order. `np.broadcast_to` returns a view that refuses to be written to for this reason. The one here does not. Mark it with `wide.flags.writeable = False` if you pass it on.

Gradients go the opposite way. What was used in a million places collects a million contributions, so the backward step of broadcasting is a *sum* over the stretched axes.

## Afterwards

<details>
<summary>How does NumPy subtract a row from a million rows without copying it?</summary>

It gives the row a new axis with a stride of 0, so that each step to the next row stays in the same place.

</details>

<details>
<summary>Do the shapes (4, 3) and (4,) fit together?</summary>

No. They are lined up at the right end, and 3 meets 4. `v[:, None]` makes a column of the shape (4, 1), which fits.

</details>

<details>
<summary>What is the backward step of broadcasting?</summary>

A sum over the axes that were stretched.

</details>
