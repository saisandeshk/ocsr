---
name: db-sql-date-diff
title: From February to March
tags: [sql, time]
difficulty: Intermediate
---

## Statement

A library charges for every day that a book comes back too late. Between February 26 and March 2 lie 4 days, or 5 in a leap year. Nobody wants to count this by hand, and a plain minus between two dates gives a number that has nothing to do with days.

Today is 2026-03-10. Write a query that lists the loans that are or were late: `title`, and the number of `days` after the due date. A book that is still out counts until today.

### Example

```text output
+--------+------+
| title  | days |
+--------+------+
| Momo   |   28 |
| Walden |    5 |
| Emma   |    4 |
| Faust  |    3 |
+--------+------+
```

### Rules

- `due` and `returned` are texts of the form `2026-02-26`. `returned` is NULL as long as the book is out.
- A book that comes back on the due date is not late. A book that is not due yet is not late either.
- `days` is a whole number.
- The most days come first. Books with the same number come in the alphabetical order of their titles.

### Hints

<details>
<summary>Hint 1: what does the minus see?</summary>

Run `SELECT '2026-03-02' - '2026-02-26'`. SQLite makes numbers from the two texts and reads only as far as it can. How far is that?

</details>

<details>
<summary>Hint 2: a number for each day</summary>

`julianday(x)` counts the days since a fixed day long ago. The difference between two such numbers is the number of days in between. It is a decimal number, and `CAST(… AS INTEGER)` makes a whole one of it.

</details>

<details>
<summary>Hint 3: a book that is still out</summary>

Until which day does its lateness count? `COALESCE` can put this day in the place of the missing one.

</details>

## Theory

### Dates are not decimal numbers

After 28 comes 1, after 12 comes 1, and every fourth year there is one day more. No calculation with the digits of a date gets this right. The way out is to number the days one after the other. The *Julian day* does this since noon of a day in the year 4714 before our era. For the difference, it does not matter where the count begins.

| day | `julianday` |
| --- | --- |
| 2026-02-26 | 2461097.5 |
| 2026-02-28 | 2461099.5 |
| 2026-03-01 | 2461100.5 |
| 2026-03-02 | 2461101.5 |

The numbers go up by one per day, straight across the end of the month. They end in .5 because the count begins at noon and a date means midnight.

## Explanation

`'2026-03-02' - '2026-02-26'` is 2026 minus 2026, so 0. For *Faust*, which was due in December and came back in January, it gives 1. This looks like "one day late", and it is the difference of the years.

The comparison `returned > due` needs no calculation. Texts of this form sort like the days they stand for.

In PostgreSQL, a column has the type `date`, and there `returned - due` is the number of days, as an integer. Between two `timestamp` values, it gives an interval with hours.

If hours come into it, cutting off is not the same as counting days: from 23:00 to 01:00 it is two hours, and the date has changed once. Say which one you mean. For "one month later" there is no fixed number of days at all, and January 31 plus one month needs a rule of its own.

"Today" stands in the query as a fixed day, so that the result can be checked. In real life, it is `date('now')`, and the same query gives another answer tomorrow.

## Afterwards

<details>
<summary>Why does '2026-03-02' - '2026-02-26' give 0 in SQLite?</summary>

Both are texts. SQLite reads a number from the beginning of each, which is the year, and subtracts the years.

</details>

<details>
<summary>How do you count the days between two dates in SQLite and in PostgreSQL?</summary>

In SQLite with `julianday(b) - julianday(a)`. In PostgreSQL, two values of the type `date` can be subtracted directly.

</details>
