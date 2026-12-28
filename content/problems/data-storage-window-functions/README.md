---
name: data-storage-window-functions
title: Three ways to number, in one pass
tags: [databases, sorting]
difficulty: Intermediate
---

## Statement

`ROW_NUMBER`, `RANK` and `DENSE_RANK` sound like three questions about every other row: how many are better, how many different values are better? Asked one by one, that is $n^2$ comparisons. A database sorts the rows once and then walks through them, with a small note for each group. All three numbers come out of the same walk.

Write `number_rows(groups, values)`. Row $i$ belongs to the group `groups[i]` and has the value `values[i]`. In each group, the *largest* value comes first. Return three lists, `(row_number, rank, dense_rank)`, each with one integer per row, in the order in which the rows came in.

- `row_number` counts the rows of the group: 1, 2, 3, …
- `rank` is 1 plus the number of rows in the group with a larger value.
- `dense_rank` is 1 plus the number of *different* larger values in the group.

### Example

In group `a`, the value 9 occurs twice. In group `b`, no two values are equal, so the three numbers agree.

```python
groups = ["a", "a", "b", "a", "b", "a"]
values = [7, 9, 3, 9, 5, 4]
row_number, rank, dense_rank = number_rows(groups, values)
print(row_number)
print(rank)
print(dense_rank)
```

```text output
[3, 1, 2, 2, 1, 4]
[3, 1, 2, 1, 1, 4]
[2, 1, 2, 1, 1, 3]
```

### Rules

- Of rows with equal values, the one that came in first gets the smaller `row_number`.
- The values can be anything that `<` compares, such as texts. A minus sign in front of them is not possible.
- Sort once and walk through once. 50,000 rows in one group take well under a second.
- Nothing that is passed in gets changed. Without rows, the three lists are empty.

### Hints

<details>
<summary>Hint 1: sort positions, not values</summary>

The results have to go back to the rows from which they came. `sorted(range(n), key=…)` gives the positions in the order of the values, and with a position you know where to write.

</details>

<details>
<summary>Hint 2: what does the note say?</summary>

You come to the next row of a group. If its value is the same as the one before, `rank` and `dense_rank` stay. If not, each of them jumps to a new number. What do you need to remember about the group to know both?

</details>

<details>
<summary>Hint 3: rank from the row number</summary>

At the first row with a new value, all rows before it in the group are larger. How many are these?

</details>

## Theory

### One step from row to row

Walk through a group from the largest value down. At each row, the row number $r$ goes up by one. If the value is new, all $r - 1$ rows before it are larger, and one more step has been reached:

| value | row number | rank | dense rank |
| --- | --- | --- | --- |
| 9 | 1 | 1 | 1 |
| 9 | 2 | 1 (same value) | 1 (same value) |
| 7 | 3 | 3 = row number | 2 = 1 + 1 |
| 4 | 4 | 4 = row number | 3 = 2 + 1 |

So four numbers per group are enough: the last value, and the three counters. The walk costs $n$ steps. The sort costs $n \log n$, and it is what makes the query expensive.

## Explanation

The rows are sorted by their value alone, and the groups are mixed. This does not matter, since every group has a note of its own. One could also sort by group and value, as databases do. Then a single note is enough, which begins anew whenever the group changes, and the groups may be as many as there are rows.

`reverse=True` keeps the order of equal elements, so the first of two equal rows stays first. With `sorted(…)[::-1]`, the last one would come first.

If you look at the plan of a query with `OVER` in PostgreSQL, you see a `Sort` below a `WindowAgg`. Several window functions with the same `PARTITION BY` and `ORDER BY` share one sort. An index that already has this order saves it altogether.

## Afterwards

<details>
<summary>What does a database have to do before it can compute RANK for all rows?</summary>

Sort the rows by group and value. After that, one walk through them is enough.

</details>

<details>
<summary>How do you get the rank from the row number during the walk?</summary>

If the value is new, the rank is the row number. If it is the same as the one before, the rank stays.

</details>
