---
name: dl-tensor-reduction-ops
title: The axis you name is the one that goes
tags: [deep-learning, tensor-ops]
difficulty: Intermediate
---

## Statement

The mean over a batch leaves one number for each feature. The largest score over the classes leaves one prediction for each example. Both take one axis away, and most mistakes with them come from naming the other one.

A sum along axis 0 adds the slices `a[0]`, `a[1]`, … to each other. A sum along axis 1 adds `a[:, 0]`, `a[:, 1]`, … The axis you name is the one you walk along, and it is gone afterwards:

```text
            a                 sum along axis 0     sum along axis 1
     [[1  2  3]
      [4  5  6]]                 [5  7  9]              [6  15]

shape  (2, 3)                      (3,)                  (2,)
```

Write three reductions, `sum_`, `mean_` and `max_`, by walking along the axis yourself. All of them take `(a, axis=None, keepdims=False)`. With an axis, `max_` returns two arrays, `(values, indices)`: the largest numbers, and where along the axis they stand.

### Example

Scores of two examples for three classes. The indices are the predicted classes.

```python
scores = np.array([[0.1, 2.0, 0.3], [1.5, 0.2, 0.9]])
values, indices = max_(scores, axis=1)
print(values, indices)
```

```text output
[2.  1.5] [1 0]
```

### Rules

- `axis` may be negative: -1 is the last one. Without an axis, all numbers of `a` are reduced to a single one.
- `keepdims=True` leaves a length of 1 where an axis has gone, so that the result broadcasts against `a`.
- `True` counts as 1. The mean of `[True, True, False, True]` is 0.75, which is how an accuracy is computed.
- Without an axis, `max_` returns the largest number alone. Among equal ones, the first index counts.
- Do without NumPy's own reductions: `np.sum`, `np.mean`, `np.max`, `np.argmax`, `np.add.reduce`, the methods of the same names and their relatives.

### Hints

<details>
<summary>Hint 1: walking along axis 0</summary>

`for part in a` gives you `a[0]`, `a[1]`, and so on. What do you do with each part to get the sum along axis 0? What does it start from?

</details>

<details>
<summary>Hint 2: any other axis</summary>

`np.moveaxis(a, axis, 0)` brings an axis to the front and leaves the others in their order. Without an axis, `a.reshape(-1)` is a single axis with all the numbers.

</details>

<details>
<summary>Hint 3: the largest, and where it stands</summary>

Keep two arrays, the best values so far and their indices. A new part is better in some places and not in others: that comparison is an array of booleans, and `np.where` uses it to renew both. Start from the first part, since all numbers may be negative.

</details>

## Explanation

One helper brings the axis to the front, and one puts the length of 1 back. In between, each reduction is a loop over whole slices, so the other axes need no thought.

The sum starts from the whole number 0. That is what makes booleans count: `0 + True` is 1, while two arrays of booleans added to each other stay booleans, and `True + True` is `True`.

`torch.max(x, dim=1)` returns values and indices, as here. `np.max` returns only the values, and `np.argmax` the indices. The real reductions run in compiled code, and they add in pairs of pairs (NumPy) or in several running sums, so that rounding errors grow more slowly than along one chain.

## Afterwards

<details>
<summary>`x` has the shape `(32, 10, 64)`. Which shapes have `x.sum(axis=1)` and `x.sum(axis=1, keepdims=True)`?</summary>

`(32, 64)` and `(32, 1, 64)`. Only the second one broadcasts against `x`.

</details>

<details>
<summary>Logits have the shape `(batch, classes)`. Along which axis do you take the largest to get a prediction for each example?</summary>

Along axis 1, or -1: the classes are what you compare, and that axis goes. The result has the shape `(batch,)`.

</details>

<details>
<summary>How does `torch.max(x, dim=1)` differ from `np.max(x, axis=1)`?</summary>

It returns two tensors, the largest values and their indices. NumPy returns the values alone.

</details>
