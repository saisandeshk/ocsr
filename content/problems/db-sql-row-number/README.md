---
name: db-sql-row-number
title: Only the latest row of each
tags: [sql, window-functions]
difficulty: Intermediate
---

## Statement

Whenever a parcel moves, a row is added: where it is, and when it got there. Nothing is ever overwritten. So "where are my parcels now?" means: for each parcel, the *last* row. This is one of the most frequent questions to a database, and a plain `GROUP BY` cannot answer it. It gives the last time, but not the place that belongs to it.

Write a query with one row for each parcel: `parcel`, `place` and `at` of its latest row, in the order of the parcels.

### Example

```text output
+--------+----------+------------------+
| parcel | place    | at               |
+--------+----------+------------------+
| A7     | Lyon     | 2026-03-02 18:00 |
| B2     | Oslo     | 2026-03-01 09:00 |
| C5     | Customer | 2026-03-03 11:30 |
+--------+----------+------------------+
```

### Rules

- Times are texts of the form `2026-03-02 18:00`, so they sort in the right order.
- Two rows of a parcel may have the same time. Then the one with the larger `id` was entered later, and counts.
- Exactly one row per parcel.

### Hints

<details>
<summary>Hint 1: number the rows of each parcel</summary>

If the rows of each parcel had numbers, 1 for the latest, 2 for the one before, you could take those with the number 1. `ROW_NUMBER() OVER (PARTITION BY … ORDER BY …)` gives such numbers.

</details>

<details>
<summary>Hint 2: where the number can be used</summary>

`WHERE` runs before the numbers exist. So compute them in an inner query, and filter in the outer one: `SELECT … FROM (SELECT …, ROW_NUMBER() … AS n FROM moves) WHERE n = 1`.

</details>

## Theory

### A window keeps the rows

`GROUP BY` melts the rows of a group into one. A *window function* looks at the same group and writes its answer next to each row, without losing any. `PARTITION BY parcel` says which rows belong together, and `ORDER BY` in the window says in which order they are numbered.

There are three ways to number rows:

| Values | `ROW_NUMBER` | `RANK` | `DENSE_RANK` |
| --- | --- | --- | --- |
| 9 | 1 | 1 | 1 |
| 9 | 2 | 1 | 1 |
| 7 | 3 | 3 | 2 |

If you need exactly one row, only `ROW_NUMBER` does it. With `RANK`, two rows with the same time would both be number 1.

## Explanation

The order `at DESC, id DESC` puts the latest row first and settles ties. Without the second part, one of the tied rows would come out, and which one could change from run to run.

SQLite has a shortcut: `SELECT parcel, place, MAX(at) … GROUP BY parcel` takes `place` from the row with the largest time. Other databases do not promise that, and it does not settle ties, so do not get used to it.

The same pattern gives "the three best of each": `n <= 3`.

## Afterwards

<details>
<summary>How do you get the latest row of each group?</summary>

Number the rows of each group with `ROW_NUMBER() OVER (PARTITION BY … ORDER BY … DESC)` in an inner query, and keep those with the number 1.

</details>

<details>
<summary>Why does a GROUP BY with MAX(time) not answer the question?</summary>

It gives the latest time, but the other columns of that row are lost. They would have to be found again with a join.

</details>
