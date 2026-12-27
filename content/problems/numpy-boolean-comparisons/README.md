---
name: numpy-boolean-comparisons
title: Which rows can be trusted?
tags: [numpy, masks, data-cleaning]
difficulty: Beginner
---

## Statement

Sensors send a row of numbers every minute. Some rows are broken: a number is missing, written as `nan`, or it lies far outside of what is possible. Before you do anything with the data, you want to know which rows are fine.

A comparison such as `x > 5` gives an array of the same shape with `True` and `False`, a *mask*. Masks can be joined, counted, and used to pick rows.

Write two functions, without a loop.

`good_rows(table, low, high)` takes a table $(N, D)$ and the limits for each column, $(D,)$ each. It returns a mask $(N,)$: `True` for the rows in which *every* number is there and lies between the limits of its column, both ends included.

`share_of_gaps(table)` returns for each column the share of rows in which the number is missing, $(D,)$.

### Example

The second row has a temperature of 900 degrees, and in the third the humidity is missing.

```python
table = np.array([[21.5, 40.0], [900.0, 41.0], [22.0, np.nan], [19.0, 55.0]])
fine = good_rows(table, low=np.array([-30.0, 0.0]), high=np.array([60.0, 100.0]))
print(fine)
print(table[fine])
print(share_of_gaps(table), (~fine).sum())
```

```text output
[ True False False  True]
[[21.5 40. ]
 [19.  55. ]]
[0.   0.25] 2
```

### Rules

- The mask has the type `bool`.
- `table` is not changed.

### Hints

<details>
<summary>Hint 1: what a missing number says</summary>

`nan` answers `False` to every comparison: `nan > 5`, `nan < 5`, and even `nan == nan`. What does this mean for the question "is it between the limits?" And what does it mean for the question "is it outside?"

</details>

<details>
<summary>Hint 2: and, for whole arrays</summary>

`and` asks a whole array whether it is true, which NumPy refuses to answer. For element by element, there is `&`. It binds tighter than `>=`, so each comparison needs its own brackets.

</details>

<details>
<summary>Hint 3: a row is good if all of it is</summary>

You have a mask of the shape $(N, D)$ and want one of the shape $(N,)$. Which of the methods `all` and `any` do you need, and along which axis?

</details>

## Theory

### Asking for the good or for the bad

These two look the same and are not:

```python
good = ((table >= low) & (table <= high)).all(axis=1)
good = ~((table < low) | (table > high)).any(axis=1)
```

For a row with `nan`, the first says no: `nan >= low` is false. The second says yes: `nan` is neither below nor above, so nothing speaks against the row. A missing number slips through whenever you ask for what is wrong. Ask for what is right.

### Counting with masks

`True` counts as 1 and `False` as 0. So `mask.sum()` is a number of hits and `mask.mean()` a share. Along an axis, both answer the question for each row or column.

## Explanation

`low` and `high` have the shape $(D,)$ and line up with the columns by themselves.

`&`, `|` and `~` are the signs for *and*, *or* and *not* on arrays. Without brackets, `table >= low & table <= high` reads as `low & table` in the middle, and that raises an error that does not name the real mistake.

`np.isnan(table).mean(axis=0)` is the whole second function. The mean over the rows is `axis=0`: this axis disappears, and one number per column is left.

Picking with a mask, `table[fine]`, makes a copy. Assigning to it, `table[~fine] = 0`, changes the table itself.

## Afterwards

<details>
<summary>What do `nan > 5`, `nan <= 5` and `nan == nan` return?</summary>

`False`, all three. `np.isnan` is the way to ask for missing numbers.

</details>

<details>
<summary>How do you count the values above 5 in each column of a table?</summary>

`(table > 5).sum(axis=0)`

</details>

<details>
<summary>Why does `x > 0 and x < 5` fail for an array, and what does one write?</summary>

`and` needs a single yes or no. For each element one writes `(x > 0) & (x < 5)`, with the brackets.

</details>
