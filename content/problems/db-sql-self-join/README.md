---
name: db-sql-self-join
title: Two meetings in one room
tags: [sql, joins, time]
difficulty: Intermediate
---

## Statement

The rooms of an office can be booked by everyone, and nobody checks. So it happens that two meetings are in the same room at the same time. To find them, each meeting has to be compared with the others. They all stand in one table, and a table can be joined with itself.

Write a query that lists every conflict once: the `room`, the number of one meeting as `meeting`, and the number of the other as `other`. `meeting` is the smaller number.

### Example

```text output
+------+---------+-------+
| room | meeting | other |
+------+---------+-------+
| Red  |       1 |     2 |
| Red  |       1 |     5 |
| Red  |       2 |     5 |
| Red  |       3 |     5 |
+------+---------+-------+
```

Meeting 3 begins when meeting 2 ends. This is no conflict.

### Rules

- All meetings are on the same day. Times are texts such as `'09:30'`, and every meeting ends after it begins.
- The rows are sorted by `meeting`, and then by `other`.

### Hints

<details>
<summary>Hint 1: one table, two names</summary>

`FROM meetings a JOIN meetings b ON …` puts each meeting next to each one, itself included. From now on, `a` and `b` are two tables for the database.

</details>

<details>
<summary>Hint 2: with itself, and twice</summary>

Meeting 1 overlaps with meeting 1. And if 1 and 2 are a conflict, then 2 and 1 come out as well. One single comparison of the two numbers removes both.

</details>

<details>
<summary>Hint 3: when do two meetings not overlap?</summary>

That is the shorter question. Either `a` is over when `b` begins, or `b` is over when `a` begins. In every other case, they overlap.

</details>

## Theory

### Overlap from its opposite

Two time spans can lie in many ways to each other: one begins first, one is inside the other, both are equal. Instead of listing them all, one asks when they do *not* overlap:

$$\text{end}_a \le \text{begin}_b \quad \text{or} \quad \text{end}_b \le \text{begin}_a$$

The opposite of "one or the other" is "neither of the two":

$$\text{end}_a > \text{begin}_b \quad \text{and} \quad \text{end}_b > \text{begin}_a$$

Two conditions cover all cases.

### Each pair once

With $n$ meetings, the join looks at $n^2$ pairs. In $n$ of them, a meeting stands next to itself. The others come in twos, $(a, b)$ and $(b, a)$. If one asks for $a < b$, exactly one of each two remains, and none with itself: $n(n-1)/2$ pairs.

## Explanation

`a.id <> b.id` would remove the pairs of a meeting with itself, but keep both directions, and the list of conflicts would be twice as long. `<` does both things at once. It always works with a column whose values never repeat.

If one forgets the room, meetings in different rooms are in conflict. If one writes `>=` for the times, every meeting that follows directly on another one is reported.

In PostgreSQL, one can go further and let the table refuse such bookings in the first place: a range type and an `EXCLUDE` constraint say "no two rows with the same room and overlapping times". A query finds the conflict afterwards, and the constraint does not let it happen.

## Afterwards

<details>
<summary>How do you compare all rows of a table with each other, each pair once?</summary>

Join the table with itself under two names, and ask for `a.id < b.id`.

</details>

<details>
<summary>When do two time spans overlap?</summary>

When each of them begins before the other one ends.

</details>
