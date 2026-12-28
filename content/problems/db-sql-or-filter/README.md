---
name: db-sql-or-filter
title: A seat to Bergen or to Voss
tags: [sql]
difficulty: Beginner
---

## Statement

You want to go to Bergen or to Voss, whichever works out, and the train must have a free seat. This is one sentence for you. For the database, it is three conditions, and it does not read them from left to right.

Write a query that lists the trains you can take: `time`, `destination` and `seats`, the number of free seats.

### Example

```text output
+-------+-------------+-------+
| time  | destination | seats |
+-------+-------------+-------+
| 09:15 | Voss        |     4 |
| 11:20 | Bergen      |    12 |
| 16:05 | Bergen      |     1 |
+-------+-------------+-------+
```

### Rules

- One free seat is enough.
- The trains come in the order of their times. No two leave at the same time.

### Hints

<details>
<summary>Hint 1: a train that is full</summary>

If the train at 07:30 is in your result, look at its seats. Which part of your condition let it in?

</details>

<details>
<summary>Hint 2: times before plus</summary>

In 2 + 3 · 4, the 3 belongs to the 4. In `A OR B AND C`, the B belongs to the C. How do you change this in arithmetic?

</details>

## Theory

### AND binds more tightly than OR

`AND` is worked out before `OR`, as the product comes before the sum. So the database reads

```sql
destination = 'Bergen' OR destination = 'Voss' AND seats > 0
```

as "to Bergen, in any case, or to Voss with a free seat". Line breaks and spaces do not change this. Parentheses do.

With `NOT`, it goes one step further: it binds the most tightly of all three. `NOT a OR b` is `(NOT a) OR b`.

## Explanation

The query without the parentheses finds four trains, and three of them are right. In a long list, nobody notices the full one at 07:30. Whenever both words occur in one condition, set the parentheses, even where they are not needed. The next reader does not have to think about it.

Here one can also get by without `OR`: `destination IN ('Bergen', 'Voss') AND seats > 0`. The list is one condition, and there is nothing left to mix up.

A mistake that looks similar is `destination = 'Bergen' OR 'Voss'`. The right side is a text and not a comparison. SQLite turns it into a number, which gives 0, so false, and Voss is never found. PostgreSQL gives an error.

## Afterwards

<details>
<summary>How does a database read a OR b AND c?</summary>

As `a OR (b AND c)`. `AND` comes before `OR`, as the product comes before the sum.

</details>

<details>
<summary>How can you avoid the mix of OR and AND when one column may have several values?</summary>

With a list: `destination IN ('Bergen', 'Voss')` is a single condition.

</details>
