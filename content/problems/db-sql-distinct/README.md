---
name: db-sql-distinct
title: Who has played whom
tags: [sql, sets]
difficulty: Intermediate
---

## Statement

A chess club writes down its games: who had the white pieces, and who had the black ones. For the next round, you want to know which pairs have already met. Ada against Ben and Ben against Ada is the same pair, whoever had white, and however often they have played.

Write a query with one row for each pair that has met. `player` is the one whose name comes first in the alphabet, and `opponent` is the other one.

### Example

```text output
+--------+----------+
| player | opponent |
+--------+----------+
| Ada    | Ben      |
| Ada    | Cem      |
| Cem    | Dora     |
+--------+----------+
```

### Rules

- The rows are sorted by `player`, and then by `opponent`.
- Every member has a different name, and nobody plays alone.

### Hints

<details>
<summary>Hint 1: which rows are equal?</summary>

`SELECT DISTINCT white, black` gives four rows. Look at the two in which Ada and Ben occur. Are they equal, column by column?

</details>

<details>
<summary>Hint 2: always in the same order</summary>

If the name that comes first in the alphabet always stood in the first column, equal pairs would be equal rows. In SQLite, `MIN(a, b)` with two arguments gives the smaller of two values in a row.

</details>

## Theory

### DISTINCT looks at the whole row

`DISTINCT` stands once, at the beginning, and it is about all columns of the result together. Two rows are the same only if they agree in every column. So the more columns you show, the fewer rows disappear: with `id` or the day of the game in the list, all rows are different, and `DISTINCT` does nothing.

Parentheses do not change this. `SELECT DISTINCT (white), black` looks as if it were about the first column alone. The parentheses are around an ordinary column and are ignored.

The way out here is an idea that helps far beyond SQL: bring each thing into *one agreed form*, and only then compare. Here the form is "in the order of the alphabet".

## Explanation

`MIN(white, black)` and `MAX(white, black)` put each pair into the agreed form, and after that `DISTINCT` sees that the first, the second and the fourth game are the same. NULL counts as equal to NULL here, in contrast to `=`.

In PostgreSQL, `MIN` works only on many rows, and the functions for two values are called `LEAST` and `GREATEST`.

If you also want to know how often they have played, group instead:

```sql
SELECT MIN(white, black) AS player, MAX(white, black) AS opponent, COUNT(*) AS games
FROM games
GROUP BY 1, 2
```

`DISTINCT` is a group for each row without a count. When it is there to hide rows that a join has doubled, it is the wrong tool: look for the reason of the doubling instead.

## Afterwards

<details>
<summary>To which columns does DISTINCT apply in SELECT DISTINCT a, b?</summary>

To both together. A row disappears only if another one agrees with it in every column of the result.

</details>

<details>
<summary>How do you find equal pairs when the order within a pair does not matter?</summary>

Put every pair into the same order first, the smaller value to the left, and then remove the equal rows.

</details>
