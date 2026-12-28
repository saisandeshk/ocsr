---
name: numpy-basic-indexing
title: A block, or only its corners? (rows and columns by number)
tags: [numpy, indexing]
difficulty: Intermediate
---

## Statement

You want rows 0 and 2 and columns 1 and 3 of a table, four numbers. `table[[0, 2], [1, 3]]` returns two. NumPy has walked through both lists together, as with `zip`: the element in row 0 and column 1, and the one in row 2 and column 3.

The second trap is about writing. `table[[0, 2]][:, [1, 3]]` shows the right block. If you assign to it, nothing happens to the table: the first pair of brackets has made a copy, and the values are written into that.

Write three functions. `rows` and `columns` are lists of numbers, which may have different lengths and any order.

- `block(table, rows, columns)` returns the block, `(len(rows), len(columns))`.
- `set_block(table, rows, columns, value)` writes `value` into the block of the table itself, and returns nothing. `value` is a number, or an array with the shape of the block.
- `risk(covariance, chosen, weights)` is a place where this is needed. `covariance` is $(D, D)$ for all shares on the market. Somebody owns only the shares in the list `chosen`, with the `weights` $w$, $(K,)$. With the block $C$ of these shares, return the spread of the whole:

$$\sqrt{w^\top C\, w}$$

### Example

```python
table = np.arange(12).reshape(3, 4)
print(table[[0, 2], [1, 3]])
print(block(table, [0, 2], [1, 3]))
table[[0, 2]][:, [1, 3]] = -1
print(table[0], end=" ")
set_block(table, [0, 2], [1, 3], -1)
print(table[0])
covariance = np.array([[4.0, 1.0, 3.8], [1.0, 9.0, 0.0], [3.8, 0.0, 4.0]])
for pair in ([0, 1], [0, 2]):
    print(pair, round(risk(covariance, pair, np.array([0.5, 0.5])), 2))
```

```text output
[ 1 11]
[[ 1  3]
 [ 9 11]]
[0 1 2 3] [ 0 -1  2 -1]
[0, 1] 1.94
[0, 2] 1.97
```

Shares 0 and 2 have the smaller spreads, 2 each, and yet they are the worse pair: they rise and fall together.

### Rules

- The rows and columns of the block have the order of the lists. A number may be negative and counts from the end then.
- `block` returns a copy, and `table` is not changed by it. A row may be asked for twice.
- `risk` returns a `float`. The matrix is never changed.

### Hints

<details>
<summary>Hint 1: two axes instead of one</summary>

If two index arrays stand in the brackets, NumPy brings them to a common shape by the usual rules, and the result has this shape. Which shapes must the two have so that $R$ rows and $K$ columns give $(R, K)$?

</details>

<details>
<summary>Hint 2: there is a helper for it</summary>

`np.ix_(rows, columns)` makes these two arrays. One pair of brackets is enough then, for reading and for writing.

</details>

## Theory

### The rule for several lists

Index arrays are broadcast against each other, and the result takes their common shape. At each place of it stands `table[r, c]` with the $r$ and the $c$ from this place.

```text
rows (2,)      columns (2,)      result (2,)      pairs
[0, 2]         [1, 3]            (0,1) (2,3)

rows (2, 1)    columns (2,)      result (2, 2)    a grid
[[0],          [1, 3]            (0,1) (0,3)
 [2]]                            (2,1) (2,3)
```

A column of row numbers against a row of column numbers gives each with each. `np.ix_` does nothing but add these axes of length 1.

A slice behaves differently: `table[0:2, 1:4]` is always a block. Lists and slices look alike in the brackets, and only one of the two is zipped.

## Explanation

If the two lists have different lengths, NumPy raises an error, and you notice. The dangerous case is a block that is square, as with a covariance: `covariance[chosen, chosen]` is without any error the *diagonal*, $(K,)$.

Assigning works if there is exactly one pair of brackets on the left. `table[i] = …` calls a method of the table that writes. In `table[a][b] = …`, only the last pair is a writing one, and what stands before it is a new array if `a` is a list or a mask. With a slice for `a` it would be a view, and it would work. pandas has the same problem and warns about it: use `df.loc[rows, columns] = …`.

Matlab and R return a block here, and so does `df.loc[rows, columns]`. PyTorch does what NumPy does: `t[rows][:, columns]` for reading, or `t[rows[:, None], columns]` for both.

## Afterwards

<details>
<summary>What does <code>a[[0, 2], [1, 3]]</code> return for a matrix?</summary>

Two elements, $a_{01}$ and $a_{23}$. The lists are walked through together. For the block, use `a[np.ix_([0, 2], [1, 3])]`.

</details>

<details>
<summary>Why does <code>a[[0, 2]][:, 1] = 5</code> change nothing in <code>a</code>?</summary>

The first pair of brackets holds a list, so it makes a copy. The 5 is written into the copy, which nobody keeps.

</details>
