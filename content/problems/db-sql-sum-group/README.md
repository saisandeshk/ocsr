---
name: db-sql-sum-group
title: What came and what went
tags: [sql, aggregation]
difficulty: Intermediate
---

## Statement

A storeroom writes down every movement: 40 bags of flour came, 15 bags went. How much is there *now* stands nowhere. It has to be computed from both kinds of rows, and to check it, one wants to see both sums next to each other.

Write a query with one row for each item: `item`, the pieces that `came`, the pieces that `went`, and the `stock`, which is the difference.

### Example

```text output
+-------+------+------+-------+
| item  | came | went | stock |
+-------+------+------+-------+
| Flour |   60 |   15 |    45 |
| Salt  |   25 |    0 |    25 |
| Sugar |   30 |   30 |     0 |
+-------+------+------+-------+
```

### Rules

- `kind` is `'in'` or `'out'`, and `pieces` is positive.
- An item from which nothing was ever taken has `went` 0. The other way round, an item can have `came` 0. Then something is wrong, and it should be seen.
- The items come in alphabetical order.

### Hints

<details>
<summary>Hint 1: two sums over the same group</summary>

`WHERE kind = 'in'` removes the other half of the rows for the whole query. You need a sum that sees all rows and counts some of them as 0.

</details>

<details>
<summary>Hint 2: a value that depends on the row</summary>

`CASE WHEN … THEN … ELSE … END` is a value like any other, and it can stand inside `SUM(…)`.

</details>

## Theory

### From rows to columns

`GROUP BY item, kind` would give the right sums, but below each other: one row for what came and one for what went. To subtract them, they have to stand in the same row.

A condition *inside* the sum does it. For each row of the group, `CASE` says what it contributes: its pieces, or 0. Every row is looked at once, and any number of such columns can be filled in the same pass. Turning the values of a column into columns of their own is called a *pivot*.

### A sum of nothing is NULL

What if the `ELSE 0` is left out? Then the rows of the other kind contribute NULL, which `SUM` skips. As long as there is one row of the right kind, nothing changes. If there is none, all contributions are NULL, and so is the sum. For the salt, `went` is NULL, and 25 minus NULL is NULL as well: the stock of the salt is unknown, although nothing was ever taken.

## Explanation

`ELSE 0` makes sure that every group has something to add. The stock needs no `SUM` of its own if one writes the difference, but one can also put the sign into the `CASE`: `SUM(CASE WHEN kind = 'in' THEN pieces ELSE -pieces END)`.

SQLite and PostgreSQL have a shorter form: `SUM(pieces) FILTER (WHERE kind = 'in')`. It reads well, and it has no `ELSE`. So it gives NULL for the salt and needs a `COALESCE(…, 0)` around it.

Counting works in the same way: `SUM(CASE WHEN … THEN 1 ELSE 0 END)` counts the rows that meet a condition. A `COUNT` with `ELSE 0` counts them all, since 0 is a value.

## Afterwards

<details>
<summary>How do you get two sums with different conditions into one row?</summary>

With the condition inside the sum: `SUM(CASE WHEN … THEN x ELSE 0 END)`, once for each column.

</details>

<details>
<summary>What is the SUM of a group in which every value is NULL?</summary>

NULL, and not 0. Whatever is computed with it is NULL as well.

</details>
