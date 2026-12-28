---
name: db-sql-case-when
title: What was not measured is not poor
tags: [sql, null]
difficulty: Beginner
---

## Statement

A city measures the fine dust in its air and shows a word next to each station instead of a number. The limits are fixed. One of the sensors has no value today, and with a query that is written in a hurry, it gets the worst grade of all.

Write a query with one row for each station: `station`, the value `dust`, and the `level`:

- `'good'` up to 10,
- `'fair'` above 10 and up to 25,
- `'poor'` above 25,
- `'unknown'` without a value.

### Example

```text output
+---------+------+---------+
| station | dust | level   |
+---------+------+---------+
| Bridge  | 25.5 | poor    |
| Harbor  | 25.0 | fair    |
| Hill    | 10.0 | good    |
| Park    |  8.0 | good    |
| School  | NULL | unknown |
| Tunnel  | 61.5 | poor    |
+---------+------+---------+
```

### Rules

- The limits belong to the better level: 10 is `'good'`, and 25 is `'fair'`.
- `dust` can have digits after the point, such as 10.5.
- The stations come in alphabetical order.

### Hints

<details>
<summary>Hint 1: the first one wins</summary>

`CASE WHEN … THEN … WHEN … THEN … ELSE … END` goes through its conditions from the top and stops at the first that is true. So the second condition does not have to repeat what the first one has settled.

</details>

<details>
<summary>Hint 2: who gets to the ELSE?</summary>

Go through the conditions with NULL. Is `NULL <= 10` true? Is `NULL <= 25`? Where does the school end up?

</details>

## Theory

### ELSE means "none of these is true"

Every condition with NULL is unknown, and unknown is not true. So a missing value passes by all conditions and falls into `ELSE`. If `ELSE` was meant as "everything above 25", there is suddenly something in it that was never measured.

A way of thinking that helps: write a condition for every level that you *know* something about, also for the last one, and leave `ELSE` for what you did not think of. `WHEN dust > 25 THEN 'poor' ELSE 'unknown'` is right by itself, without a test for NULL.

If there is no `ELSE`, the result for the rest is NULL.

## Explanation

The order of the conditions carries information. Since the first one takes everything up to 10, the second one gets only larger values, and `dust <= 25` is enough. If you exchange the two, everything up to 25 is `'fair'`, and nothing is ever `'good'`.

Conditions such as `BETWEEN 11 AND 25` have a hole: 10.5 fits nowhere and falls through to the `ELSE`.

`CASE` is a value and can stand wherever a value can: in `ORDER BY`, to sort the levels in a sensible order instead of by the alphabet, or [inside a sum](db-sql-sum-group). There is a short form, `CASE x WHEN 1 THEN …`, which compares with `=`. `CASE x WHEN NULL` is therefore never true.

## Afterwards

<details>
<summary>Where does a row with NULL end up in a CASE with conditions such as x &lt;= 10?</summary>

In the `ELSE`, since no condition is true for it. Without an `ELSE`, the result is NULL.

</details>

<details>
<summary>Why does the order of the WHEN branches matter?</summary>

The first true condition wins, and the others are not looked at. A wide condition at the top takes the rows away from the narrow ones below it.

</details>
