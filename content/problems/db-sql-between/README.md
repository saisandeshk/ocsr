---
name: db-sql-between
title: The last day of March is missing
tags: [sql, time]
difficulty: Beginner
---

## Statement

A parking garage writes down each payment with its time. On the first of April, the bookkeeper needs all payments of March. "Between the first and the thirty-first" is how one says it, and it is how one loses the money of a whole day.

Write a query that lists the payments of March 2026: `id`, `paid_at` and `cents`.

### Example

```text output
+----+------------------+-------+
| id | paid_at          | cents |
+----+------------------+-------+
|  2 | 2026-03-01 00:00 |   450 |
|  3 | 2026-03-17 12:05 |   200 |
|  4 | 2026-03-30 23:59 |   350 |
|  5 | 2026-03-31 08:15 |   900 |
|  6 | 2026-03-31 23:59 |   150 |
+----+------------------+-------+
```

### Rules

- Times are texts of the form `2026-03-31 08:15`, always with hours and minutes. Texts of this form sort in the order of time.
- Midnight at the beginning of a day belongs to this day.
- The payments come in the order of their times.

### Hints

<details>
<summary>Hint 1: which payments are lost?</summary>

Try `paid_at BETWEEN '2026-03-01' AND '2026-03-31'`, and compare the result with the table. What do the missing ones have in common?

</details>

<details>
<summary>Hint 2: is it larger or smaller?</summary>

Two texts are compared character by character. `2026-03-31 08:15` begins with all of `2026-03-31` and then goes on. Which of the two is larger?

</details>

<details>
<summary>Hint 3: where March ends</summary>

You do not have to name the last moment of March. What is the first moment that no longer belongs to it?

</details>

## Theory

### A day is not a point

`BETWEEN a AND b` means `>= a AND <= b`, with both ends. For whole numbers, this is what one wants. For days, `2026-03-31` looks like a whole day, but in a comparison with a time it is a single point: the very beginning of the day. Everything that happens after it lies outside.

So the end has to be moved. The last moment of March would be 23:59, but what about 23:59:30? However exact one is, there is something in between. The first moment of April has no such trouble:

$$\text{first of March} \le t < \text{first of April}$$

Such a range is called *half open*: the beginning belongs to it, the end does not. Months cut in this way fit together without a gap, and no payment counts twice.

## Explanation

The two conditions also free you from the question of how many days the month has. For February, it is `>= '2026-02-01'` and `< '2026-03-01'`, in leap years as well.

In PostgreSQL, with a column of the type `timestamp`, the mistake is the same: `'2026-03-31'` becomes midnight at the beginning of this day. There, `BETWEEN '2026-03-01' AND '2026-04-01'` has the opposite fault: a payment at midnight on the first of April counts in March and in April.

One also sees `substr(paid_at, 1, 7) = '2026-03'`. The result is right. But the database has to cut every single text before it can compare, and an index on `paid_at` is of no use. A comparison of the bare column with two limits can use it.

## Afterwards

<details>
<summary>What does BETWEEN '2026-03-01' AND '2026-03-31' leave out, if the column holds times?</summary>

Almost the whole last day. The end counts as the beginning of March 31, and everything later is larger.

</details>

<details>
<summary>How do you write a condition for all times of a month?</summary>

From the first of the month on, and before the first of the next: `t >= '2026-03-01' AND t < '2026-04-01'`.

</details>
