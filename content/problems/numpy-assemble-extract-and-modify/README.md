---
name: numpy-assemble-extract-and-modify
title: Three clicks at one place, counted once
tags: [numpy, indexing, counting]
difficulty: Intermediate
---

## Statement

A page records where people click, as rows and columns of a coarse grid. For the heat map, each click adds 1 to its cell. `heat[rows, columns] += 1` runs without an error, and every cell holds 0 or 1, however often it was clicked. If the same cell stands in the lists three times, NumPy reads its value three times, adds 1 each time to the *old* value, and writes the same result three times.

Write two functions without a Python loop.

- `heat_map(rows, columns, shape)`: `rows` and `columns` are integer arrays $(N,)$, one entry per click. Return an integer array of the given `shape` with the number of clicks in each cell.
- `best_scores(players, points, count)`: `players` is an integer array $(N,)$ with the number of the player of each game, from 0 to `count - 1`, and `points` $(N,)$ holds the points. Return the highest points of each player, a float array `(count,)`, and `-inf` for whoever has not played.

### Example

```python
rows, columns = np.array([0, 1, 1, 1]), np.array([2, 0, 0, 1])
wrong = np.zeros((2, 3), dtype=int)
wrong[rows, columns] += 1
print(wrong)
print(heat_map(rows, columns, (2, 3)))
print(best_scores(np.array([0, 2, 0, 2]), np.array([7.0, 5.0, 3.0, 9.0]), 4))
```

```text output
[[0 0 1]
 [1 1 0]]
[[0 0 1]
 [2 1 0]]
[  7. -inf   9. -inf]
```

### Rules

- Without any clicks, all cells are 0.
- Points can be negative.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: one after the other</summary>

Functions such as `np.add` and `np.maximum` have a method `at`, which goes through the indexes one by one and works with the *new* value each time. Its arguments are the array that is changed, where, and with what.

</details>

<details>
<summary>Hint 2: where to begin</summary>

What must stand in the array before the first game, so that any number of points is higher?

</details>

## Theory

### What `a[i] += 1` really means

Python makes three steps out of it:

```text
t = a[i]          read: one value for each entry in i
t = t + 1         calculate, with whole arrays
a[i] = t          write: if a place comes several times, the last one stays
```

With `i = [5, 5, 5]` and `a[5] = 0`, `t` is `[0, 0, 0]`, then `[1, 1, 1]`, and in the end 1 is written into `a[5]` three times.

The same holds for a plain `a[i] = values`: if a place comes several times, only the last value is left. For `best_scores`, `best[players] = np.maximum(best[players], points)` therefore compares each game with the old best, and then the last game of a player wins, not the best one.

## Explanation

`np.add.at(heat, (rows, columns), 1)` does it in the order of the clicks. For counting, `np.bincount` is faster. It knows only one axis, so give each cell one number first: `np.bincount(rows * width + columns, minlength=height * width).reshape(height, width)`. The argument `minlength` matters: without it, the result ends at the last cell that was clicked.

Another way is to sort the entries by player and to cut at the borders between them, `np.maximum.reduceat`. It needs special care for players without a game.

This is one of the few places where a vectorized line and the loop that it replaces give different results without any error. It matters wherever indexes can repeat: histograms, the gradient of an [embedding](seq-embeddings-embedding-backward) in which a word occurs twice, forces between particles. In PyTorch, the functions are `index_add_` and `scatter_reduce_`, and `index_put_` has the argument `accumulate=True` for exactly this reason.

## Afterwards

<details>
<summary>What does <code>a[[5, 5, 5]] += 1</code> do?</summary>

It adds 1 to `a[5]`, not 3. All three read the old value, and all three write the same result.

</details>

<details>
<summary>What are the two ways to count with repeated indexes in NumPy?</summary>

`np.add.at(a, i, 1)`, which goes through the entries one by one, and `np.bincount`, which is faster and counts on one axis.

</details>
