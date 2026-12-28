---
name: numpy-practical-broadcasting-patterns
title: Every one against every other
tags: [numpy, broadcasting]
difficulty: Beginner
---

## Statement

A column of $N$ and a row of $K$ make a table of $N \times K$ in which each meets each. This one pattern replaces most double loops, and there is always the same trick: give one of the two arrays an axis of length 1, and NumPy stretches both.

```text
              1    2    3
             ---------------
labels  2 |   F    T    F
        3 |   F    F    T            labels[:, None] == np.arange(1, 4)
        3 |   F    F    T
```

Write three functions, without a loop.

`one_hot(labels, classes)` takes $(N,)$ whole numbers from 0 to `classes - 1` and returns a table $(N, \text{classes})$ of floats: 1 in the column of the label, 0 elsewhere.

`gaps(a, b)` takes two arrays of times, $(N,)$ and $(M,)$, and returns for each time in `a` the distance to the nearest one in `b`, $(N,)$.

`rescale(X)` takes a table $(N, D)$ and moves each *column* to the range from 0 to 1: its smallest value becomes 0 and its largest 1. A column in which all values are equal becomes 0.

### Example

```python
print(one_hot(np.array([2, 0, 2]), 3))
print(gaps(np.array([1.0, 7.5]), np.array([0.0, 5.0, 9.0])))
print(rescale(np.array([[1.0, 50.0], [3.0, 50.0], [2.0, 50.0]])))
```

```text output
[[0. 0. 1.]
 [1. 0. 0.]
 [0. 0. 1.]]
[1.  1.5]
[[0.  0. ]
 [1.  0. ]
 [0.5 0. ]]
```

### Rules

- A column with equal values leads to no warning and no `nan`.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: a column out of a row</summary>

`a[:, None]` has the shape $(N, 1)$. What is the shape of `a[:, None] - b`, and what stands in row $i$ and column $j$?

</details>

<details>
<summary>Hint 2: one number for each column</summary>

The smallest value of each column is `X.min(axis=0)`, with the shape $(D,)$. Does it line up with $(N, D)$ as it is?

</details>

<details>
<summary>Hint 3: dividing by a width of 0</summary>

Where the width is 0, the numerator is 0 as well. If you divide by 1 there, the result is the one that is asked for.

</details>

## Theory

### How to find the right axis

Write the shapes below each other, at the right end, and write the shape you want below them:

```text
a[:, None]     N  1
b                 M
result         N  M
```

If a line does not fit, insert a `None` where an axis is missing. This takes ten seconds and replaces trying around.

### What it costs

The table has $N \cdot M$ entries, and they all exist at the same time. For two arrays of 100,000 times each, that is 80 gigabytes, for an answer of 100,000 numbers. The broadcast is the clear solution, and for large arrays there is a better one: sort `b`, and look up each `a` with `np.searchsorted`. The nearest is one of the two neighbors.

## Explanation

`(labels[:, None] == np.arange(classes))` gives truth values, and `.astype(float)` makes numbers of them. `np.eye(classes)[labels]` is a second way: it picks a row of the identity matrix for each label.

For the columns, no `keepdims` is needed: $(D,)$ lines up with the last axis. For the *rows*, `X.min(axis=1)` has the shape $(N,)$ and does not. There one needs `keepdims=True`, and if $N = D$ happens to hold, the mistake gives no error but wrong numbers.

`np.where(width > 0, width, 1)` changes only the divisor. The numerator is 0 in such a column.

In a model, `rescale` would keep the smallest value and the width of the *training* data and use them for new rows as well. A new value can then lie below 0 or above 1.

## Afterwards

<details>
<summary>How do you get a table of all differences between two arrays `a` and `b`?</summary>

`a[:, None] - b`, with the shape (N, M).

</details>

<details>
<summary>Why does `X - X.mean(axis=0)` work without more, and `X - X.mean(axis=1)` not?</summary>

Shapes are lined up at the right. The means of the columns fit to the last axis, those of the rows need a second axis of length 1: `keepdims=True`.

</details>
