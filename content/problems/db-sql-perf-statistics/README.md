---
name: db-sql-perf-statistics
title: How many rows will one value leave?
tags: [sql, statistics, performance]
difficulty: Intermediate
---

## Statement

Before a database answers a query, it has to choose a way, and for that it wants to know how many rows will come out. It cannot count them, because counting is as much work as answering. So it keeps a few numbers about each column and estimates. The most important one: if a column has 5 different values in 12 rows, a condition such as `bike = 7` will leave about 12 / 5 = 2.4 rows.

The table holds the rides of a bike rental. Write a query with one row for each of the columns `bike`, `station` and `coupon`:

- `name`: the name of the column,
- `different`: how many different values it has,
- `per_value`: how many rows a condition `column = value` leaves on average, rounded to one decimal.

The column that narrows it down most comes first.

### Example

```text output
+---------+-----------+-----------+
| name    | different | per_value |
+---------+-----------+-----------+
| coupon  |         2 |       1.5 |
| bike    |         5 |       2.4 |
| station |         3 |       4.0 |
+---------+-----------+-----------+
```

### Rules

- Most rides have no coupon. Then `coupon` is `NULL`, and no condition `coupon = …` ever finds the row. It does not count for that column.
- Sort by `per_value`, and by `name` if two are equal.
- Each column has at least one value.

### Hints

<details>
<summary>Hint 1: one column first</summary>

`COUNT(DISTINCT bike)` gives the different values. By which number of rows do you divide for `coupon`? Think of what `COUNT(coupon)` counts, compared to `COUNT(*)`.

</details>

<details>
<summary>Hint 2: three rows out of three columns</summary>

Write a query for each column, with the name as a text: `SELECT 'bike' AS name, …`. `UNION ALL` puts the three results under each other.

</details>

<details>
<summary>Hint 3: 12 / 5 is 2</summary>

A division of whole numbers drops the rest. One of the two has to be a decimal number.

</details>

## Theory

### What the average is good for

Let a column have $n$ rows with a value, and $d$ different values. If you ask for a value that stands in the table, you get $n / d$ rows on average over all values. The share of the table is $1 / d$. This share is called the *selectivity* of the condition.

It decides whether an index is worth it. With an average of 1.5 rows, an index on `coupon` leads nearly to the row itself. With 4 rows out of 12, one on `station` spares little. A column with two values, such as yes and no, is usually not worth an index at all.

## Explanation

`COUNT(*)` counts rows, and `COUNT(coupon)` counts rows with a value. With `COUNT(*)`, the result for `coupon` would be 12 / 2 = 6 rows, and the best column would seem to be the worst. PostgreSQL keeps the share of the `NULL`s as a number of its own for this reason.

The average is only right if all values are about equally frequent. Eight of the twelve rides began at the harbor, and the estimate says 4. A database that relied on it would be wrong by a factor of 2 here, and in large tables by a factor of thousands. That is why it also stores the most frequent values with their shares, and a [histogram](db-sql-perf-histogram-stats) for the rest.

In SQLite, `ANALYZE` computes these averages for each index and stores them in the table `sqlite_stat1`, as a text like `12 3`: 12 rows, about 3 for each value. In PostgreSQL, they are in the view `pg_stats`. There they come from a sample, 30,000 rows as a rule, even if the table has billions. The number of different values is the hardest one to guess from a sample.

## Afterwards

<details>
<summary>How does a database estimate the rows for a condition column = value?</summary>

It divides the number of rows by the number of different values. For values that are known to be frequent, it uses their stored share.

</details>

<details>
<summary>What does COUNT(column) count?</summary>

The rows in which the column has a value. Rows with `NULL` are left out. `COUNT(*)` counts all rows.

</details>

<details>
<summary>When is n / d a bad estimate?</summary>

When some values are far more frequent than others.

</details>
