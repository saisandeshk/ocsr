---
name: db-sql-cross-join
title: The shifts that nobody has taken
tags: [sql, joins, sets]
difficulty: Intermediate
---

## Statement

A help line has three shifts a day. Whoever takes one, enters it into the table `plan`. What you need to know on Monday morning are the shifts that *nobody* has entered. But they stand nowhere: a table holds what is, and not what is missing.

So you first have to say what there should be. Write a query that lists all combinations of a day and a shift that do not occur in the plan: `day` and `shift`.

### Example

```text output
+------------+-------+
| day        | shift |
+------------+-------+
| 2026-06-02 | early |
| 2026-06-03 | late  |
| 2026-06-03 | night |
+------------+-------+
```

### Rules

- Every day in `days` should have every shift in `shifts`.
- Several people can be entered for the same shift.
- The rows are sorted by `day`, and then by the name of the shift.

### Hints

<details>
<summary>Hint 1: the full plan</summary>

How many rows would a plan without gaps have, with one person for each shift? Which join puts every day next to every shift, without any condition?

</details>

<details>
<summary>Hint 2: take away what is there</summary>

You now have the list of what should be, and the table of what is. The [plants without water](db-sql-not) asked the same question. `EXCEPT` between two queries is another way.

</details>

## Theory

### Every row with every row

A `CROSS JOIN` has no `ON`. Each row of one table is put next to each row of the other, so $m$ rows and $n$ rows give $m \cdot n$. Here, 3 days and 3 shifts are 9 places to fill.

Mostly, such a result is an accident: somebody forgot the condition, and two tables with 10,000 rows give a hundred million. Here it is what one wants. The cross join builds the grid, and the grid shows where nothing is.

## Explanation

The same pattern repairs a frequent fault in reports. "Sales per day and shop" with a `GROUP BY` has no row for a shop that sold nothing on a day. In a chart, the line then goes straight from Monday to Wednesday, as if Tuesday had been in between. The remedy: all days cross join all shops, then a `LEFT JOIN` to the sales, and `COALESCE(…, 0)`.

If there is no table of days, one makes it. PostgreSQL has `generate_series('2026-06-01', '2026-06-30', interval '1 day')`. In SQLite, a [recursive query](db-sql-recursive-cte) counts them up.

A comma in `FROM days, shifts` is a cross join as well. It is better to write the two words: then the reader knows that you meant it.

## Afterwards

<details>
<summary>How do you find combinations that are missing in a table?</summary>

Build all combinations with a `CROSS JOIN`, and take away those that are there, with `NOT EXISTS` or `EXCEPT`.

</details>

<details>
<summary>How many rows does a CROSS JOIN of 200 and 30 rows have?</summary>

6,000: every row of one table with every row of the other.

</details>

<details>
<summary>A report per day has no line for a day without sales. Why?</summary>

`GROUP BY` makes groups only from rows that exist. The list of all days has to come from somewhere else, and the sales are joined to it.

</details>
