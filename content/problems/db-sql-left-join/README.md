---
name: db-sql-left-join
title: Where have the free rooms gone?
tags: [sql, joins]
difficulty: Intermediate
---

## Statement

A small hotel has a table of rooms and a table of bookings, one row for each room and night. At the front desk, one wants to see *all* rooms for tonight, with the guest where there is one. The free rooms are the interesting ones, and they are the ones that get lost.

Write a query that lists every room with its `guest` in the night of 2026-05-04, or NULL if the room is free: `room` and `guest`.

### Example

```text output
+--------+-------+
| room   | guest |
+--------+-------+
| Attic  | NULL  |
| Blue   | Lopez |
| Garden | NULL  |
| Tower  | Haas  |
+--------+-------+
```

The Garden room was taken the night before. Tonight it is free.

### Rules

- Every room appears, also one that was never booked.
- The rooms come in alphabetical order.
- A room has at most one booking for a night.

### Hints

<details>
<summary>Hint 1: a join that keeps</summary>

`LEFT JOIN` keeps every row of the table on its left. Where no partner is found, the columns of the other table are NULL.

</details>

<details>
<summary>Hint 2: what is a partner here?</summary>

A booking for the same room, from another night, is no partner tonight. Where do you say what a partner is, and where do you say which rows of the finished result may stay?

</details>

<details>
<summary>Hint 3: the row that was kept is thrown away</summary>

For the Attic, `night` is NULL after the join. What does `WHERE night = '2026-05-04'` do with this row?

</details>

## Theory

### ON comes before WHERE

The database works in two steps.

1. The join looks for the partners of each room. `ON` says what a partner is. Rooms without one are kept, with NULL in the columns of the booking.
2. `WHERE` goes through the finished rows and throws out those for which its condition is not true.

A condition on the night in step 2 meets the rows that step 1 has kept. Their `night` is NULL, the comparison is unknown, and they go. The `LEFT JOIN` has done its work, and it is undone in the same query. What remains is an ordinary join.

In an inner join, it makes no difference where the condition stands. This is why the mistake is so common: the habit comes from there.

## Explanation

"A booking of this room for tonight" is what a partner is, so both parts belong into `ON`.

A repair that one often sees is `WHERE night = '2026-05-04' OR night IS NULL`. It brings back the Attic, which was never booked. The Garden stays lost: it found a partner, the booking of the night before, and so its `night` is not NULL.

A rule for reading other people's queries: a condition on the *right* table of a `LEFT JOIN` in `WHERE` is a mistake, unless it is `IS NULL`. That one is wanted, when one looks for [rows without a partner](db-sql-not). Conditions on the left table belong into `WHERE`.

## Afterwards

<details>
<summary>In a LEFT JOIN, what is the difference between a condition in ON and one in WHERE?</summary>

`ON` says what counts as a partner, and rows without one stay. `WHERE` comes after that and throws out finished rows, also those that the join has kept.

</details>

<details>
<summary>A LEFT JOIN gives fewer rows than the left table has. What do you look for?</summary>

For a condition on the right table in `WHERE`. It is not true for the rows without a partner, whose columns are NULL.

</details>
