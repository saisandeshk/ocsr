---
name: db-sql-union
title: Two equal sales are one too few
tags: [sql, set-operations]
difficulty: Beginner
---

## Statement

A bakery has two tables of payments, one for cash and one for cards. At the end of the week, the question is how much came in on each day, no matter how it was paid. The rows of both tables have to go under each other, into one long list, and then be added up. SQL has two words for "under each other", and one of them loses money.

Write a query with one row for each day: `day`, `payments` (how many there were in both tables together) and `cents` (their sum), in the order of the days.

### Example

```text output
+------------+----------+-------+
| day        | payments | cents |
+------------+----------+-------+
| 2026-03-02 |        5 |  2710 |
| 2026-03-03 |        3 |  1630 |
| 2026-03-04 |        1 |   700 |
| 2026-03-05 |        1 |   640 |
+------------+----------+-------+
```

### Rules

- Each payment counts, also if there is another one of the same amount on the same day.
- A day can have payments in one of the tables only.
- The `id` is counted in each table for itself. The same number can occur in both.

### Hints

<details>
<summary>Hint 1: one list first</summary>

`SELECT … FROM cash UNION … SELECT … FROM cards` puts two results under each other. In brackets, it can stand after `FROM` like a table, and then be grouped by day.

</details>

<details>
<summary>Hint 2: count the rows</summary>

Run the inner part alone. The two tables have ten rows together. How many does your list have?

</details>

## Theory

### A set and a list

`UNION` treats its two inputs as sets. In a set, a thing is there or not, but never twice. So it throws away every row that is equal to another one, whether the two come from different tables or from the same one. `UNION ALL` puts one list after the other and leaves everything as it is.

In the table `cash`, there are two payments of 250 cents on March 2: two people who bought the same thing. Without their `id`, the rows are equal, and `UNION` makes one of them.

Taking the `id` along looks like a way out. But both tables count from 1, so payment 1 in cash and payment 1 by card can also agree in day and amount.

## Explanation

The trap is that nothing looks wrong. Every day is there, and the sums are a little too small. The more payments there are, the more of them are equal.

`UNION` is also the more expensive one. To find equal rows, the database has to sort all of them or put them into a hash table. `UNION ALL` hands on each row as it comes. So write `UNION ALL` unless you want the duplicates gone, as in "all cities where we have customers or suppliers".

The columns are matched by position and not by name. If the second `SELECT` had `cents, day`, SQLite would put amounts into the column of the days. PostgreSQL refuses if the types do not fit, but it does not notice two swapped columns of the same type. The names come from the first `SELECT`.

Why not a join? A join puts rows *next to* each other, and it would pair every cash payment with every card payment of the day. Adding up afterward counts most of them several times.

## Afterwards

<details>
<summary>What is the difference between UNION and UNION ALL?</summary>

`UNION` keeps each different row once. `UNION ALL` keeps all rows.

</details>

<details>
<summary>Does UNION also remove duplicates within one of the tables?</summary>

Yes. It looks at the whole result, wherever the rows come from.

</details>

<details>
<summary>How are the columns of the two parts matched?</summary>

By their position. The names of the second part do not matter.

</details>
