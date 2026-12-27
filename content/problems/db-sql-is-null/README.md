---
name: db-sql-is-null
title: Everyone who has not said yes
tags: [sql, null]
difficulty: Beginner
---

## Statement

You have invited people to a dinner. Some have said yes, some no, some maybe, and some have not answered at all. For those, the column `answer` is NULL. Before you order the food, you want to ask everyone again who has not said yes.

Write a query that lists these guests with their `name` and their `answer`.

### Example

```text output
+-------+--------+
| name  | answer |
+-------+--------+
| Jonas | NULL   |
| Priya | no     |
| Lena  | NULL   |
| Omar  | maybe  |
+-------+--------+
```

### Rules

- An answer is `'yes'`, `'no'`, `'maybe'` or NULL.
- The guests come in the order of their `id`.

### Hints

<details>
<summary>Hint 1: count before you look closer</summary>

There are 6 guests, and 2 have said yes. How many rows should come out? How many does your query give?

</details>

<details>
<summary>Hint 2: ask the database</summary>

Run `SELECT name, answer <> 'yes' FROM guests`. What stands next to Jonas?

</details>

<details>
<summary>Hint 3: the question that NULL can answer</summary>

A comparison with NULL gives no answer. There is a test of its own that asks whether something is missing: `IS NULL`.

</details>

## Theory

### A third answer

NULL is not a value. It marks a place where a value is missing. "Is the missing answer different from yes?" Perhaps, perhaps not. SQL does not guess, and the comparison gives neither true nor false but *unknown*:

| `answer` | `answer = 'yes'` | `answer <> 'yes'` |
| --- | --- | --- |
| `'yes'` | true | false |
| `'no'` | false | true |
| NULL | unknown | unknown |

`WHERE` keeps a row only if its condition is *true*. So Jonas is not in the list of those who said yes, and not in the list of the others. Two opposite questions together do not give all guests.

With `OR`, one true side is enough, whatever the other side is. So a second condition that is true for the missing answers brings them back.

## Explanation

`answer <> 'yes'` alone gives Priya and Omar. The query runs, the rows are right, and two are missing. Nothing tells you. When a condition contains "not", ask what it does to the empty places.

`answer = NULL` does not help either. It is unknown for every row, even for those where the answer is missing, and the result is always empty.

There is a shorter way: a comparison that takes NULL for a value like any other. The standard and PostgreSQL call it `answer IS DISTINCT FROM 'yes'`. SQLite knows it too, and also writes `answer IS NOT 'yes'`.

## Afterwards

<details>
<summary>Which rows does WHERE answer &lt;&gt; 'yes' leave out, besides those with a yes?</summary>

All rows in which `answer` is NULL. The comparison is unknown for them, and `WHERE` keeps only what is true.

</details>

<details>
<summary>What does WHERE answer = NULL give?</summary>

Never a row. A comparison with NULL is unknown, even for NULL itself. The right test is `answer IS NULL`.

</details>
