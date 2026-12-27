---
name: dl-tensor-broadcasting-rules
title: Which shape two arrays make together
tags: [deep-learning, tensor-ops]
difficulty: Beginner
---

## Statement

A layer adds its bias of shape `(out,)` to a batch of shape `(batch, out)`, and nobody writes a loop for it: the smaller array is stretched. Whoever knows the rule can say the shape of a result before running anything.

Write `broadcast_shapes(shape_a, shape_b)`. It returns the shape of `a + b` for arrays of these two shapes, or `None` when they do not fit together.

Write the shapes below each other so that they end in the same column:

```text
shape_a    8  1  6  1
shape_b       7  1  5
           ----------
result     8  7  6  5
```

Then each column is on its own. Two equal lengths stay. A 1 is stretched to the other length. A missing length counts as 1. Anything else does not fit.

### Example

Predictions of shape `(64, 1)` meet targets of shape `(64,)`. They fit, and that is the trouble: a loss that takes their difference averages over 4,096 pairs instead of 64.

```python
print(broadcast_shapes((64, 10), (10,)))
print(broadcast_shapes((64, 10), (64,)))
print(broadcast_shapes((64, 1), (64,)))
```

```text output
(64, 10)
None
(64, 64)
```

### Rules

- Both shapes are tuples of lengths from 0 up. `()` is the shape of a single number, and fits everything.
- The result is a tuple.
- A length may be 0, as in an empty batch: `(0, 10)` and `(1, 10)` give `(0, 10)`.
- Write the rule yourself, without NumPy.

### Hints

<details>
<summary>Hint 1: from which side</summary>

The shapes are lined up at their last lengths. In which order would you go through a shape, so that you never have to know which of the two is longer?

</details>

<details>
<summary>Hint 2: one column</summary>

Take two lengths `a` and `b` alone. For which pairs is there no answer? In all others, one of the two is the answer. Try your rule on 1 and 0.

</details>

<details>
<summary>Hint 3: when one shape ends</summary>

`itertools.zip_longest` goes on after the shorter one has ended, and `fillvalue` says what stands in the place of what is missing. Collect the lengths from the last to the first, and turn them around at the end.

</details>

## Theory

### Why stretching costs nothing

An array is a block of numbers and, for each axis, a step: how many bytes further the next element lies. Along a stretched axis that step is 0. Every index leads to the same number, so a bias of 10 numbers acts as 64 rows without being copied:

```python
import numpy as np

bias = np.arange(10.0)
print(np.broadcast_to(bias, (64, 10)).strides)
```

```text output
(0, 8)
```

Only a length of 1 can be stretched this way. With 2 numbers for 64 rows there would be no single step that leads from each row to the right one.

## Explanation

Both shapes are read backwards, so their last lengths meet, and `fillvalue=1` supplies what the shorter one lacks. In each column the answer is the length that is not 1.

Many write `max(a, b)` for that. It is right for every length except 0: a 1 beside a 0 is stretched to 0, and the result is empty. Empty batches do occur, for example when a filter leaves nothing over.

`np.broadcast_shapes` and `torch.broadcast_shapes` do the same for any number of shapes, and raise an error where this function returns `None`.

## Afterwards

<details>
<summary>Do the shapes `(32, 10)` and `(32,)` fit together?</summary>

No. The shapes are lined up at the end, so the 32 stands below the 10. With `(32, 1)` it works, and each row gets a number of its own.

</details>

<details>
<summary>Your predictions have shape `(64, 1)` and the targets `(64,)`. What does `((pred - target) ** 2).mean()` compute?</summary>

The mean over a `(64, 64)` table: every prediction against every target. There is no error, and the loss is wrong. Give both the same shape first.

</details>
