---
name: db-sql-recursive-cte
title: How many bolts are in a bicycle?
tags: [sql, recursion]
difficulty: Advanced
---

## Statement

A bicycle needs two wheels and a frame. A wheel needs 32 spokes and a hub, and a hub needs two bolts. The table `parts` says for each thing what it is directly made of. Whoever wants to order the material for a bicycle has to go down through all levels and multiply on the way.

How deep it goes is not known in advance, so no fixed number of joins will do. Write a query that lists everything that is needed for **one** `'Bicycle'`, on all levels: `part`, and the number of `pieces`.

### Example

```text output
+-------+--------+
| part  | pieces |
+-------+--------+
| Bolt  |      8 |
| Frame |      1 |
| Hub   |      2 |
| Spoke |     64 |
| Wheel |      2 |
+-------+--------+
```

There are 8 bolts: 4 in the frame, and 2 in each of the two hubs.

### Rules

- A part can be needed in several places. It appears once, with the sum.
- Parts that belong only to other products do not appear. The bicycle itself does not appear either.
- Nothing contains itself, neither directly nor on a detour.
- The parts come in alphabetical order.

### Hints

<details>
<summary>Hint 1: the first level, and the next</summary>

The first level is a plain query: what does the bicycle consist of? For the next level, you need the first one: join its parts with `parts` again. `WITH RECURSIVE` repeats this second step on its own results until nothing new comes.

</details>

<details>
<summary>Hint 2: what has to be carried along?</summary>

Two wheels with 32 spokes each. When you go down from the wheel to the spokes, which number do you need from the level above?

</details>

<details>
<summary>Hint 3: 4 bolts here and 4 bolts there</summary>

The bolts come up twice, both times with 4 pieces. `UNION` removes equal rows, and `UNION ALL` keeps them. Which one do you need?

</details>

## Theory

### How the recursion runs

A recursive query has two halves. The first runs once and gives the first rows. The second is run again and again, each time on the rows that the *previous* round has brought, until a round brings none. All rows together are the result.

| round | new rows |
| --- | --- |
| start | Wheel 2, Frame 1 |
| 1 | Spoke 2 · 32 = 64, Hub 2 · 1 = 2, Bolt 1 · 4 = 4 |
| 2 | Bolt 2 · 2 = 4 |
| 3 | none |

Every row stands for one *way* down from the bicycle, and its number is the product of the pieces along this way. A part that can be reached in several ways has several rows. So the sum comes at the end, outside the recursion.

## Explanation

With `UNION`, the two rows "Bolt 4" are one and the same, and half of the bolts are missing. The order arrives, and two hubs cannot be mounted. For another question, `UNION` is right: *which* parts are needed, without the number. There it has a second advantage: if something did contain itself, no new row would come up at some point, and the query would end. With `UNION ALL`, it would run forever.

Inside the recursion, one cannot add up yet. Neither SQLite nor PostgreSQL allows an aggregate in the second half, because the rounds see only a part of the rows.

The same tool makes rows from nothing. All days of a month, for a [plan without gaps](db-sql-cross-join):

```sql
WITH RECURSIVE days(day) AS (
    SELECT '2026-06-01'
    UNION ALL
    SELECT date(day, '+1 day') FROM days WHERE day < '2026-06-30'
)
SELECT day FROM days
```

## Afterwards

<details>
<summary>What are the two halves of a recursive query?</summary>

A query for the first rows, and one that makes new rows from those of the previous round. It is repeated until no new row comes.

</details>

<details>
<summary>When does UNION ALL matter in a recursive query?</summary>

When equal rows have a meaning of their own, such as the same number of bolts in two different places. `UNION` would keep only one of them.

</details>

<details>
<summary>What happens in a recursion with UNION ALL if the data contain a circle?</summary>

Every round brings new rows, and the query does not end by itself.

</details>
