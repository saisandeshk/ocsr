---
name: data-science-pandas-label-vs-position
title: The row with the name 3 is not the third row (loc and iloc)
tags: [pandas, indexing]
difficulty: Beginner
---

## Statement

Each row of a table in pandas has a name, its *label*. In a new table the names are 0, 1, 2 and so on, so a name and a place look like the same thing. As soon as rows are removed or sorted, they are not: every row keeps its name and gets another place. `df.loc[3]` asks for the name, `df.iloc[3]` for the place.

A machine writes down its temperature once a minute. Faulty readings have been removed. Somebody filters the hot ones, and now wants two things that lead from this small table back to the whole one.

Write two functions. `found` holds some of the rows of `table`, in any order, with their names.

- `before(table, found)` returns, for each row of `found`, the row that stands directly in front of it in `table`. The result has the names and the order of `found`. The first row of `table` has nothing in front of it: there, all columns are missing.
- `corrected(table, found, column, value)` returns a copy of `table` in which the rows of `found` have this value in the column.

### Example

```python
import pandas as pd

table = pd.DataFrame({"minute": [0, 1, 2, 3, 4, 5, 6],
                      "temp": [71.0, 70.5, 70.0, -999.0, 95.5, 71.5, 99.0]})
table = table[table["temp"] > -100]
hot = table[table["temp"] > 90]
print(hot)
print(before(table, hot))
print(corrected(table, hot, "temp", 90.0)["temp"].tolist())
print(table.loc[5, "temp"], table.iloc[5]["temp"])
```

```text output
   minute  temp
4       4  95.5
6       6  99.0
   minute  temp
4     2.0  70.0
6     5.0  71.5
[71.0, 70.5, 70.0, 90.0, 71.5, 90.0]
71.5 99.0
```

### Rules

- Every name occurs once in `table`. Names can also be texts, and need not be in order.
- `table` and `found` are not changed.

### Hints

<details>
<summary>Hint 1: move by place, choose by name</summary>

`table.shift(1)` moves all values one place down, and the names stay where they are. So in each row now stands what was in front of it.

</details>

<details>
<summary>Hint 2: write into the copy, not into a part of it</summary>

`copy[mask][column] = value` writes into a table that nobody keeps. One `copy.loc[rows, column] = value` does it in one step.

</details>

## Theory

### Names stay, places change

That a row keeps its name is the whole purpose of the index. After a filter, a sort and a join, one can still say which row of the original it was. `hot.index` is the list of these names, and `table.loc[hot.index]` finds the rows again.

A place is only the answer to "how many rows are above it?". It is right for the table that you look at and for no other.

### Two ways to count to the end

`df.iloc[2:5]` gives the places 2, 3 and 4, like every slice in Python. `df.loc[2:5]` gives everything from the name 2 to the name 5, *with* the last one. With names, "one before the end" has no meaning, since a name such as `"Oslo"` has no predecessor.

## Explanation

The straight way with places is `table.iloc[places - 1]`. It works for all rows but the first: its place is 0, and place -1 is the last row of the table. No error, and a wrong neighbor. `shift` has no such corner.

The other trap is `table.loc[hot.index - 1]`. In the example, this asks for the names 3 and 5, and there is no row with the name 3 any more. That at least is an error. In a table that was sorted, every name exists, and it is the wrong row.

In older versions of pandas, `df["temp"][df["temp"] > 90] = 90` did change the table, with a warning, and the same thing with the brackets the other way round did not. Since pandas 3 neither of them does. One `loc` with rows and column always works.

If the old names are of no use, `reset_index(drop=True)` gives new ones. Do that at the end, and not before you have joined everything that still needs them.

## Afterwards

<details>
<summary>What is the difference between `df.loc[3]` and `df.iloc[3]`?</summary>

`loc` looks for the row with the name 3, and `iloc` takes the fourth row from the top. After a filter or a sort, these are different rows.

</details>

<details>
<summary>Why does `df[df["x"] > 5]["y"] = 0` change nothing?</summary>

The filter makes a new table, and the assignment goes into that one. `df.loc[df["x"] > 5, "y"] = 0` writes into `df`.

</details>
