---
name: db-sql-perf-query-hints
title: Two indexes, and the wrong one is chosen
tags: [sql, statistics, indexes, performance]
difficulty: Intermediate
---

## Statement

A help desk asks for the open tickets of one person. There is an index on `done` and one on `email`, and SQLite can use only one of them here. Two of the twelve tickets came from Ana, and nine of the twelve are open. The index on `email` is the better one by far, and SQLite takes the other. It has never looked at the data. As long as it knows nothing, it assumes that both narrow it down equally well.

One could name the right index in the query. That is called a *hint*, and it stays in the query for years, also when the data has changed. The better way is to let the database look.

Write a script of two statements.

1. Let the database collect statistics about its tables. There is one word for this.
2. Select `id` and `subject` of the tickets of `ana@example.com` that are not done, sorted by `id`.

To see which index is taken, put `EXPLAIN QUERY PLAN` in front of the `SELECT`, and run the script with and without the first statement. Take it away again when you are done.

### Example

The result of the second statement:

```text output
+----+---------------+
| id | subject       |
+----+---------------+
|  6 | Page is empty |
+----+---------------+
```

### Rules

- After your script, SQLite takes the index on `email` for such a search by itself, also in a query of someone else that has no hint.
- It chooses by the data. In a table in which nearly everything is done and all tickets come from the same person, it takes the index on `done`.
- Both indexes stay as they are.

### Hints

<details>
<summary>Hint 1: the word</summary>

The database is to analyze its tables. In PostgreSQL, the statement has the same name.

</details>

<details>
<summary>Hint 2: what it has found out</summary>

After the first statement, there is a table `sqlite_stat1`. Look into it with `SELECT * FROM sqlite_stat1`. The text `12 6` means: 12 rows, and about 6 of them for each value.

</details>

## Theory

### What SQLite knows before and after

| Index on | Before | After |
| --- | --- | --- |
| `done` | nothing | `12 6`: 12 rows, 6 for each value |
| `email` | nothing | `12 2`: 12 rows, 2 for each value |

Without statistics, SQLite takes the same guess for every index, about 10 rows for a condition with `=`. Then small things decide, such as the length of the entries: numbers are shorter than texts. With statistics, it compares 6 with 2.

In a table with a million tickets of 50,000 people, it would be 500,000 against 20. Whoever takes the wrong index fetches half of the table row by row, and that is worse than having no index at all.

## Explanation

A hint is an answer that was right once. When the data changes, nobody goes through all queries and checks whether the hints still fit. Statistics can be renewed, and then all queries profit.

SQLite has two kinds of hints. `FROM tickets INDEXED BY tickets_by_email` names the index, and the query fails if the index is gone. A plus, as in `+done = 0`, makes a condition useless for any index. In PostgreSQL, hints come with extensions. MySQL and Oracle have them built in.

SQLite never collects statistics by itself. Its authors advise running `PRAGMA optimize` now and then, which calls `ANALYZE` where it is worth it. PostgreSQL does it in the background, after about a tenth of a table has changed. Right after a large import this has not happened yet, and then the first queries can be very slow. So `ANALYZE` belongs at the end of every import.

What if the statistics are there and the plan is still bad? Then the averages hide something: [a few values that are very frequent](db-sql-perf-statistics), or two columns that belong together. Here, an index on both columns, `(email, done)`, would settle the matter, because then nothing has to be chosen.

## Afterwards

<details>
<summary>What does ANALYZE do?</summary>

It looks at the data and stores a few numbers about it, such as the average number of rows for each value of an index. The optimizer uses them to compare plans.

</details>

<details>
<summary>What speaks against hints?</summary>

They fix a decision that depended on the data of one day. If the data changes, the plan becomes wrong, and nobody notices.

</details>

<details>
<summary>When should you run ANALYZE yourself?</summary>

After large imports and changes. In SQLite, also apart from that, because it does not do it by itself.

</details>
