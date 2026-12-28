---
name: math-vectors-matrices-tensors
title: Where in memory is this pixel?
tags: [math, tensors, memory]
difficulty: Beginner
---

## Statement

A vector has one axis, a matrix two, and a batch of color pictures four: picture, color, row, column. With any number of axes, one says *tensor*. The memory of a computer knows nothing of this. It has a single long row of places. So a tensor is a row of numbers together with a shape, and a rule for which number lies where.

The usual rule is that the last axis runs fastest. A $2 \times 3$ matrix lies in memory row after row:

```text
index    0,0  0,1  0,2  1,0  1,1  1,2
place     0    1    2    3    4    5
```

Write the two directions of this rule.

`place(index, shape)` returns the place of the entry `index`, as an `int`. `index` and `shape` are tuples of the same length.

`index_at(at, shape)` returns the index of the entry at the place `at`, as a tuple.

### Example

A batch of 2 pictures with 3 colors, 4 rows and 5 columns has 120 numbers. The very last one lies at place 119. NumPy agrees on what lies at place 67.

```python
shape = (2, 3, 4, 5)
print(place((1, 2, 3, 4), shape), place((1, 0, 0, 0), shape))
print(index_at(67, shape))
print(np.arange(120).reshape(shape)[index_at(67, shape)])
```

```text output
119 60
(1, 0, 1, 2)
67
```

### Rules

- Both work for any number of axes. A single number has the shape `()`, the index `()` and the place 0.
- The index and the place always lie inside the shape, and nothing is negative.
- Use nothing from NumPy.

### Hints

<details>
<summary>Hint 1: two axes</summary>

In a matrix with 5 columns, how many numbers lie before row 3 begins? And before the entry in row 3 and column 2?

</details>

<details>
<summary>Hint 2: one more axis</summary>

You know the place within the axes so far. Now each of these places turns into a whole row of `length` numbers. What happens to the place?

</details>

<details>
<summary>Hint 3: the way back</summary>

Begin with the axis that runs fastest. What do the quotient and the remainder tell you when you divide the place by its length?

</details>

## Theory

### One axis after the other

Let the shape be $(A, B, C)$. Before the entry $(a, b, c)$ lie $a$ full blocks of $B \cdot C$ numbers, then $b$ full rows of $C$, then $c$ single numbers:

$$\text{place} = a B C + b C + c = \big( (a) \cdot B + b \big) \cdot C + c$$

The form on the right needs no products of lengths. It takes one axis at a time: times the length, plus the index. It is how you read the number 365: three, thirty-six, three hundred sixty-five. There every axis has the length 10.

The way back takes digits off at the end. Divided by $C$, the place leaves the remainder $c$, and the quotient is the place in the shape $(A, B)$.

## Explanation

The first length plays no part in `place`. That is why more pictures can be added to a batch at the end without moving anything.

The numbers $BC$, $C$ and 1 are the *strides*: how far one has to go for one step along an axis. NumPy and PyTorch store them with each array, NumPy in bytes. With them, [a window or a transposed matrix](mlc-view-shape-strides) needs no copy.

`reshape` keeps the row of numbers and changes only the shape. So it costs nothing, and it cannot exchange two axes. A picture with the shape (rows, columns, colors), as image files give it, becomes nonsense if one reshapes it to (colors, rows, columns), as PyTorch wants it. No error comes up. The right tool is [a permutation of the axes](dl-tensor-reshape-transpose).

Fortran, MATLAB and Julia let the first axis run fastest. The same file then shows a transposed matrix.

## Afterwards

<details>
<summary>At which place lies the entry $(a, b, c)$ of a tensor with the shape $(A, B, C)$?</summary>

At $(aB + b)\,C + c$, if the last axis runs fastest.

</details>

<details>
<summary>Why does `reshape` cost nothing?</summary>

The numbers stay where they are. Only the shape is new.

</details>

<details>
<summary>You reshape an array from (rows, columns, colors) to (colors, rows, columns). What do you get?</summary>

A mess. The numbers keep their order, so the axes are not exchanged. For that one needs a permutation of the axes.

</details>
