---
name: db-sql-order-by
title: Tasks without a date go to the end
tags: [sql, null]
difficulty: Beginner
---

## Statement

A list of tasks for the week: the next one to be done stands at the top. Some tasks have no date, and they can wait. If two are due on the same day, the more important one comes first.

Write a query that shows `title`, `due` and `priority` of all tasks in this order:

1. by `due`, the earliest first, and the tasks without a date after all others,
2. on the same day, and among those without a date, by `priority`, the highest number first,
3. if this is equal as well, by `id`, the smallest first.

### Example

```text output
+-------------------+------------+----------+
| title             | due        | priority |
+-------------------+------------+----------+
| Renew the domain  | 2026-04-01 |        3 |
| Call the landlord | 2026-04-03 |        3 |
| Send the invoice  | 2026-04-03 |        2 |
| Return the books  | 2026-04-03 |        2 |
| Learn Norwegian   | NULL       |        2 |
| Tidy the archive  | NULL       |        1 |
+-------------------+------------+----------+
```

### Rules

- `due` is a text of the form `2026-04-03`, or NULL for "no date".
- `priority` is a whole number, and 3 is more important than 1.

### Hints

<details>
<summary>Hint 1: several keys</summary>

`ORDER BY a, b` sorts by `a`, and asks for `b` only where `a` is equal. Each of them has its own direction.

</details>

<details>
<summary>Hint 2: where do the gaps go?</summary>

In SQLite, NULL counts as smaller than everything, so it comes first. There are two words that you can put behind a key to change this. If you do not know them, sort first by the question whether `due` is missing.

</details>

## Theory

### A direction belongs to a single key

`ORDER BY due, priority DESC` sorts the days upwards and the priorities downwards. `DESC` belongs only to the word before it. In `ORDER BY due, priority DESC, id`, the `id` runs upwards again.

### NULL has to go somewhere

A sorted list needs a place for every row, also for those in which the key is unknown. The standard leaves the choice to the database, and they have chosen differently:

| | upwards | with `DESC` |
| --- | --- | --- |
| SQLite, MySQL, SQL Server | first | last |
| PostgreSQL, Oracle | last | first |

So a query that is right on one system can put the forgotten tasks on top on another one. `NULLS LAST` says what you want, and holds in SQLite and PostgreSQL.

## Explanation

Without `NULLS LAST`, the list begins with "Learn Norwegian". With `ORDER BY due DESC`, the gaps would go to the end, but so would the tasks that are due tomorrow.

`ORDER BY due IS NULL, due, …` works everywhere: `due IS NULL` is 0 or false for tasks with a date, and 1 or true for the others, and the small ones come first. Somewhat less good is `COALESCE(due, '9999-12-31')`. It invents a date, which one then finds in some export.

The last key, `id`, looks superfluous. It makes sure that the same question gives the same order each time. As soon as somebody shows the list [in pages](db-sql-limit), it is needed.

## Afterwards

<details>
<summary>What does ORDER BY a, b DESC mean?</summary>

Sort by `a` upwards, and where `a` is equal, by `b` downwards. `DESC` belongs only to the key before it.

</details>

<details>
<summary>Where do rows with NULL stand in a sorted result?</summary>

It depends on the system. In SQLite they come first when sorting upwards, in PostgreSQL last. `NULLS FIRST` and `NULLS LAST` settle it.

</details>
