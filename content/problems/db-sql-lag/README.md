---
name: db-sql-lag
title: Since the last reading
tags: [sql, window-functions]
difficulty: Intermediate
---

## Statement

Electricity meters only count upwards. Meter M1 says 1,200 in January and 1,290 in February, so 90 were used in between. What you want to know stands in no row: it is the difference between a row and the one *before* it.

Write a query that shows for each reading: `meter`, `day`, `reading`, and `used`, the difference to the previous reading of the same meter. For the first reading of a meter, `used` is NULL.

### Example

```text output
+-------+------------+---------+------+
| meter | day        | reading | used |
+-------+------------+---------+------+
| M1    | 2026-01-31 |    1200 | NULL |
| M1    | 2026-02-28 |    1290 |   90 |
| M1    | 2026-03-31 |    1350 |   60 |
| M2    | 2026-01-31 |     500 | NULL |
| M2    | 2026-03-31 |     740 |  240 |
+-------+------------+---------+------+
```

### Rules

- The rows come sorted by meter, and then by day.
- "Previous" means the reading before it by day, not by the order in which the rows were entered. Months may be missing, as for M2.

### Hints

<details>
<summary>Hint 1: a look at the row before</summary>

`LAG(reading) OVER (ORDER BY day)` gives the value of the row before, in the order of the days. For the first row, it gives NULL.

</details>

<details>
<summary>Hint 2: two meters in one table</summary>

What stands before M2's first reading, if all rows form a single line? `PARTITION BY` makes a line for each meter.

</details>

## Theory

### NULL spreads

`500 - NULL` is NULL. An unknown number stays unknown, whatever you subtract from it. Here that is exactly what the task wants for the first reading. There is no need for a special case.

### What a database had to do before

Without window functions, one joined the table with itself: each row with those of the same meter that are earlier, and of these the last one. With $n$ readings per meter, that makes about $n^2/2$ pairs. `LAG` sorts once and then walks through.

## Explanation

If `PARTITION BY meter` is missing, the query still runs. M2's January reading of 500 is then compared with M1's March reading of 1,350, or with the reading of another meter from the same day, and the result looks like a number. This is the mistake to look for in every query with `LAG`.

M2 used 240 from January to March. If one shows this as "used in March", it is wrong, since February is in it. When months can be missing, show the previous day as well: `LAG(day)`.

`LAG(reading, 12)` looks twelve rows back, and `LEAD` looks ahead.

## Afterwards

<details>
<summary>What does LAG give for the first row, and what happens to a difference with it?</summary>

NULL, and the difference is NULL as well.

</details>

<details>
<summary>What goes wrong if you forget PARTITION BY in a query with LAG?</summary>

The first row of one group is compared with a row of another group. The result is a wrong number, without an error.

</details>
