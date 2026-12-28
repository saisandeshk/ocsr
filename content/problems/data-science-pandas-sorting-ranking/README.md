---
name: data-science-pandas-sorting-ranking
title: "April, August, December: sorting by what words mean"
tags: [pandas, sorting]
difficulty: Intermediate
---

## Statement

A table of sales is sorted by month, and it begins with April, August, December. For a program, a month is a word, and words go by the alphabet. Sizes come out as L, M, S, XL, and grades of a rating as bad, good, okay. The right order stands nowhere in the data. Somebody has to say it.

Write `arranged(df, keys)`. `keys` is a list of pairs `(column, order)`, the most important one first. `order` is `"up"`, `"down"`, or a list of values, which then come in the order of this list. The result has the same rows with their names.

Rows that are equal in a key are arranged by the next one, and rows that are equal in all keys keep the order in which they were. Whatever a key cannot place comes last: missing values, and values that are not in its list.

### Example

```python
import pandas as pd

df = pd.DataFrame({"month": ["Mar", "Jan", "Feb", "Jan", None, "Feb"],
                   "size": ["L", "S", "XL", "M", "S", "S"],
                   "sold": [5, 7, 3, 9, 4, 3]})
print(df.sort_values("month")["month"].tolist())
months, sizes = ["Jan", "Feb", "Mar"], ["S", "M", "L", "XL"]
print(arranged(df, [("month", months), ("size", sizes)]))
print(arranged(df, [("sold", "down")]).index.tolist())
```

```text output
['Feb', 'Feb', 'Jan', 'Jan', 'Mar', nan]
  month size  sold
1   Jan    S     7
3   Jan    M     9
5   Feb    S     3
2   Feb   XL     3
0   Mar    L     5
4   NaN    S     4
[3, 1, 0, 4, 2, 5]
```

### Rules

- With `"up"` and `"down"`, missing values come last as well.
- Values that are missing and values that are not in the list are equal to each other for this key.
- `df` is not changed. A list has each value once.

### Hints

<details>
<summary>Hint 1: from the least important to the most important</summary>

If a sort keeps the order of equal rows, one can sort by the last key first and by the first key at the end. Each sort leaves the work of the ones before in place wherever it finds equals.

</details>

<details>
<summary>Hint 2: a number for each word</summary>

`column.map({"Jan": 0, "Feb": 1, "Mar": 2})` turns words into places. What is not in the dictionary becomes `nan`, and `nan` goes to the end.

</details>

## Theory

### A sort that keeps equals in order

Such a sort is called *stable*. Python's own `sorted` is stable, and so is `sort_values(kind="stable")`. The default of `sort_values` with one column is another method, which is a little faster and may swap equal rows. With twenty rows one does not notice, and with a thousand the result is suddenly another one than yesterday.

With a stable sort, several keys need nothing new: sort by size, then by month. Within each month, the sizes stay in the order that the first sort gave them.

### Down is not up, turned around

If one sorts upwards and then turns the table over, equal rows are turned around as well, and missing values stand at the top. `ascending=False` with a stable sort keeps the equals in their order.

## Explanation

pandas can keep such an order with the column: `pd.Categorical(values, categories=[...], ordered=True)`. Then `sort_values`, `groupby` and every plot use it, and `df["size"] > "M"` works. If a table is used for longer than one line, this is the better way, since the order is said once.

The other classic case are numbers that were read as text: `"10"` comes before `"9"`. There one should not mend the sort but the column, with `pd.to_numeric`.

For days there is a way that needs no list at all: write them as `2026-04-01`. Then the order of the letters is the order of the days, in every program and in every folder.

## Afterwards

<details>
<summary>What does it mean that a sort is stable, and what is it good for?</summary>

Rows that are equal keep the order that they had. So one can sort by several keys one after the other, the most important one last.

</details>

<details>
<summary>How do you sort a table by month names or sizes?</summary>

By giving each word its place, with a dictionary or an ordered category. The alphabet knows nothing about months.

</details>
